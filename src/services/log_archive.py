"""Single-writer UTC JSONL archive. Only dedicated workers touch the log directory."""
import logging
import os
import queue
import re
import stat
import threading
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from src.services.log_events import Event, make_event

logger = logging.getLogger(__name__)
MIB = 1024 * 1024
NAME = re.compile(r"twm-([0-9]{4}-[0-9]{2}-[0-9]{2})-([0-9]{3}|[1-9][0-9]{3,8})\.jsonl")


@dataclass(frozen=True)
class Policy:
    directory: Path
    max_size: int = 10 * MIB
    days: int = 30
    max_total: int = 500 * MIB
    viewer: bool = False

    @classmethod
    def load(cls):
        def enabled(key):
            return os.getenv("TWM_LOG_" + key, "").strip().lower() == "true"

        def positive(key, default):
            try:
                value = int(os.getenv("TWM_LOG_" + key, default))
                if value > 0:
                    return value
            except ValueError:
                pass
            logger.warning("Invalid TWM_LOG_%s. Using %d.", key, default)
            return default

        if enabled("FILE_ENABLED"):
            return cls(Path(os.getenv("TWM_LOG_DIR") or "/logs"),
                       positive("MAX_SIZE_MB", 10) * MIB, positive("RETENTION_DAYS", 30),
                       positive("MAX_TOTAL_MB", 500) * MIB, enabled("VIEWER_ENABLED"))


def regular(info):
    return stat.S_ISREG(info.st_mode) and info.st_nlink == 1


def managed(directory):
    files = []
    for path in directory.iterdir():
        match = NAME.fullmatch(path.name)
        if not match or match[2] == "000":
            continue
        try:
            day = date.fromisoformat(match[1])
            info = path.lstat()
        except (ValueError, FileNotFoundError):
            continue
        if not regular(info):
            continue
        if info.st_size:
            with open_regular(path, "rb") as stream:
                try:
                    first = Event.model_validate_json(stream.readline(8192))
                except ValueError:
                    continue
                if first.timestamp[:10] != match[1]:
                    continue
        files.append((day, int(match[2]), path, info.st_size))
    return sorted(files)


def open_regular(path, mode):
    def opener(name, flags):
        if path.is_symlink() and mode != "xb":
            raise OSError("Unexpected archive link")
        fd = os.open(name, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), 0o600)
        if not regular(os.fstat(fd)):
            os.close(fd)
            raise OSError("Unexpected archive entry")
        return fd

    return open(path, mode, opener=opener)


class Files:
    def __init__(self, policy):
        self.policy = policy
        self.active = None
        self.total = 0

    def inventory(self):
        directory = self.policy.directory
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        files = managed(directory)
        self.total = sum(size for _, _, _, size in files)
        return files

    def select(self, day, length):
        files = self.inventory()
        sequence = 0
        reason = "day" if self.active else "initial"
        limit = min(self.policy.max_size, self.policy.max_total)
        for stamp, number, path, size in reversed(files):
            if stamp == day:
                sequence = number
                reason = "size"
                if size + length <= limit:
                    with open_regular(path, "rb") as stream:
                        if size:
                            stream.seek(-1, os.SEEK_END)
                        if not size or stream.read(1) == b"\n":
                            return day, path, size
                        reason = "partial"
                break
        # Never reuse a partial tail or a filename occupied by a link.
        while True:
            sequence += 1
            path = self.policy.directory / f"twm-{day}-{sequence:03}.jsonl"
            try:
                with open_regular(path, "xb"):
                    # Console only. A structured event here could itself trigger rotation.
                    logger.debug("Archive file opened reason=%s sequence=%d", reason, sequence)
                    return day, path, 0
            except FileExistsError:
                continue

    def prune(self, day, active, incoming):
        files = managed(self.policy.directory)
        self.total = sum(size for _, _, _, size in files)
        expired = over_budget = 0
        for stamp, _, path, size in files:
            if path == active:
                continue
            if (day - stamp).days >= self.policy.days:
                expired += 1
            elif self.total + incoming > self.policy.max_total:
                over_budget += 1
            else:
                continue
            path.unlink()
            self.total -= size
        logger.debug("Archive retention expired=%d over_budget=%d remaining_bytes=%d",
                     expired, over_budget, self.total)

    def append(self, event):
        data = (event.model_dump_json() + "\n").encode()
        day = date.fromisoformat(event.timestamp[:10])
        limit = min(self.policy.max_size, self.policy.max_total)
        rotate = not self.active or self.active[0] != day or self.active[2] + len(data) > limit
        if rotate:
            self.active = self.select(day, len(data))
        _, path, size = self.active
        if rotate or self.total + len(data) > self.policy.max_total:
            self.prune(day, path, len(data))
        with open_regular(path, "ab") as stream:
            if stream.tell() != size:
                raise OSError("Archive changed")
            stream.write(data)
        self.active = day, path, size + len(data)
        self.total += len(data)


class Archive(logging.Handler):
    def __init__(self, policy, capacity=1024, retry=2):
        super().__init__()
        self.files = Files(policy)
        self.queue = queue.Queue(capacity)
        self.retry = retry
        self.stopping = threading.Event()
        self.thread = threading.Thread(target=self.run, name="archive", daemon=True)
        self.dropped = 0
        self.reported = 0
        self.failed = False
        self.writing_since = None

    def emit(self, record):
        if hasattr(record, "event"):
            try:
                self.queue.put_nowait(record.event)
            except queue.Full:
                self.lost()

    def lost(self):
        with self.lock:
            self.dropped += 1
            if self.dropped == self.reported + 1:
                logger.warning("Archive dropping events")

    def status(self):
        policy = self.files.policy
        stalled = self.writing_since
        degraded = (self.failed or self.dropped > self.reported
                    or stalled is not None and time.monotonic() - stalled > 5)
        return dict(health="degraded" if degraded else "ok", dropped=self.dropped,
                    queued=self.queue.qsize(), bytes_used=self.files.total,
                    max_bytes=policy.max_size, retention_days=policy.days, max_total_bytes=policy.max_total)

    def run(self):
        # A high log threshold may suppress every startup event.
        self.writing_since = time.monotonic()
        try:
            self.files.inventory()
        except (OSError, ValueError):
            self.failed = True
            logger.error("Archive unavailable. Retrying.")
        finally:
            self.writing_since = None
        while not self.stopping.is_set() or not self.queue.empty():
            try:
                event = self.queue.get(timeout=0.1)
            except queue.Empty:
                if not self.failed:
                    continue
                event = None
            self.writing_since = time.monotonic()
            try:
                if self.failed:
                    self.files.append(make_event("archive", "archive", "recovered"))
                    self.failed = False
                    logger.info("Archive available again")
                if event:
                    self.files.append(event)
                    event = None
                count = self.dropped
                if count > self.reported:
                    self.files.append(make_event("archive", "archive", "gap", level=logging.WARNING,
                                                 dropped=count - self.reported))
                    logger.warning("Archive dropped events=%d", count - self.reported)
                    self.reported = count
            except (OSError, ValueError):
                self.files.active = None
                if not self.failed:
                    logger.error("Archive unavailable. Retrying.")
                self.failed = True
                if event:
                    self.lost()
                if self.stopping.wait(self.retry):
                    break
            finally:
                self.writing_since = None

    def stop(self):
        self.stopping.set()
        self.thread.join(timeout=1)
        if self.thread.is_alive() or not self.queue.empty():
            logger.warning("Archive shutdown incomplete queued=%d", self.queue.qsize())
