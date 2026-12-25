"""Read-only, bounded archive scans isolated from FastAPI's request workers."""
import asyncio
import threading
from concurrent.futures import Future
from datetime import UTC
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError, model_validator

from src.services.log_archive import Archive, managed, open_regular
from src.services.log_events import Event, LEVELS


async def require_viewer(request: Request, response: Response):
    archive = getattr(request.app.state, "archive", None)
    if not archive or not archive.files.policy.viewer:
        raise HTTPException(404, "Not found")
    response.headers["Cache-Control"] = "no-store"
    return archive


router = APIRouter(tags=["logs"])
Viewer = Annotated[Archive, Depends(require_viewer)]
_readers = threading.BoundedSemaphore(2)


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=128)
    start: AwareDatetime | None = None
    end: AwareDatetime | None = None
    severity: str | None = None
    instance: str | None = None
    component: str | None = None
    operation: str | None = None
    outcome: str | None = None
    operation_id: str | None = None
    text: str = ""
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=50, ge=1, le=100)

    @model_validator(mode="after")
    def check_range(self):
        if self.start and self.end and self.end <= self.start:
            raise ValueError("End must follow start.")
        return self


def newest(stream, size):
    """Read the initial snapshot backwards, ignoring an unfinished last line."""
    tail = b""
    complete = False
    while size:
        length = min(size, 65536)
        size -= length
        stream.seek(size)
        block = stream.read(length)
        if len(block) != length:
            raise OSError("Archive changed")
        lines = (block + tail).split(b"\n")
        tail = lines[0][:8192]
        if not complete and len(lines) > 1:
            complete = True
            lines.pop()
        yield from reversed(lines[1:])
    if complete:
        yield tail


def scan(directory, filters, summary_only, cancelled):
    def timestamp(value):
        return value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")

    start = timestamp(filters.start) if filters.start else ""
    end = timestamp(filters.end) if filters.end else "Z"
    expected = filters.model_dump(exclude_none=True, exclude={"start", "end", "text", "limit", "offset"})
    search = filters.text.casefold()
    counts = dict.fromkeys(LEVELS, 0)
    items = []
    total = 0
    for day, _, path, size in reversed(managed(directory)):
        if not start[:10] <= day.isoformat() <= end[:10]:
            continue
        with open_regular(path, "rb") as stream:
            for line in newest(stream, size):
                if cancelled.is_set():
                    return
                try:
                    event = Event.model_validate_json(line)
                except ValidationError:
                    continue
                if not start <= event.timestamp < end:
                    continue
                if any(getattr(event, key) != value for key, value in expected.items()):
                    continue
                if search and search not in " ".join((event.message, event.operation, event.operation_id,
                                                      event.component, event.instance or "", event.outcome)).casefold():
                    continue
                if not summary_only and filters.offset <= total < filters.offset + filters.limit:
                    items.append(event)
                total += 1
                counts[event.severity] += 1
    result = dict(total=total, counts=counts)
    if not summary_only:
        result.update(items=items, offset=filters.offset, limit=filters.limit)
    return result


async def query(archive, filters, summary_only=False):
    cancelled = threading.Event()
    result = Future()

    def read():
        try:
            result.set_result(scan(archive.files.policy.directory, filters, summary_only, cancelled))
        except Exception as exc:
            result.set_exception(exc)
        finally:
            _readers.release()

    if not _readers.acquire(blocking=False):
        raise HTTPException(503, "Log archive busy.")
    result.set_running_or_notify_cancel()
    try:
        threading.Thread(target=read, daemon=True, name="archive-reader").start()
    except RuntimeError:
        _readers.release()
        raise HTTPException(503, "Log archive busy.") from None
    try:
        return await asyncio.wait_for(asyncio.wrap_future(result), timeout=30)
    except OSError:
        raise HTTPException(503, "Log archive unavailable.") from None
    finally:
        cancelled.set()


@router.get("")
async def logs(archive: Viewer, filters: Annotated[Filters, Query()]):
    return await query(archive, filters)


@router.get("/summary")
async def summary(archive: Viewer, filters: Annotated[Filters, Query()]):
    return await query(archive, filters, True)


@router.get("/status")
async def status(archive: Viewer):
    return archive.status()
