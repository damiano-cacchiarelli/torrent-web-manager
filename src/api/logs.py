"""Read-only, bounded archive scans isolated from FastAPI's request workers."""
import asyncio
import logging
import threading
from concurrent.futures import Future
from datetime import UTC
from time import monotonic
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
logger = logging.getLogger(__name__)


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
    # The browser can also search the localized versions of fixed messages.
    text_outcomes: str = Field(default="", max_length=1024)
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
    expected = filters.model_dump(exclude_none=True,
                                  exclude={"start", "end", "text", "text_outcomes", "limit", "offset"})
    search = filters.text.casefold()
    translated = set(filters.text_outcomes.split(","))
    options = {key: set() for key in ("instance", "component", "operation", "outcome")}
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
                if not summary_only:
                    for key, values in options.items():
                        value = getattr(event, key)
                        if value and len(values) < 256:
                            values.add(value)
                if not start <= event.timestamp < end:
                    continue
                if any(getattr(event, key) != value for key, value in expected.items()):
                    continue
                if search and event.outcome not in translated and search not in " ".join((
                        event.message, event.operation, event.operation_id,
                        event.component, event.instance or "", event.outcome, event.client_method or "")).casefold():
                    continue
                if not summary_only and filters.offset <= total < filters.offset + filters.limit:
                    items.append(event)
                total += 1
                counts[event.severity] += 1
    result = dict(total=total, counts=counts)
    if not summary_only:
        result.update(items=items, offset=filters.offset, limit=filters.limit,
                      options={key: sorted(values) for key, values in options.items()})
    return result


async def query(request, archive, filters, summary_only=False):
    started = monotonic()
    outcome = "failed"
    total = None
    try:
        result = await run_query(request, archive, filters, summary_only)
        if isinstance(result, Response):
            outcome = "cancelled"
        else:
            outcome = "completed"
            total = result["total"]
        return result
    finally:
        # Keep scans out of the results they measure. Never log filter values.
        logger.debug("Archive query operation=%s outcome=%s duration_ms=%d matches=%s",
                     "summary" if summary_only else "logs", outcome, round((monotonic() - started) * 1000), total)


async def run_query(request, archive, filters, summary_only):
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
    future = asyncio.wrap_future(result)
    try:
        # Stop scanning when a newer filter request supersedes this one.
        async with asyncio.timeout(30):
            while not future.done():
                await asyncio.wait([future], timeout=0.25)
                if not future.done() and await request.is_disconnected():
                    return Response(status_code=204)
            return future.result()
    except OSError:
        raise HTTPException(503, "Log archive unavailable.") from None
    finally:
        cancelled.set()
        future.cancel()


@router.get("")
async def logs(request: Request, archive: Viewer, filters: Annotated[Filters, Query()]):
    return await query(request, archive, filters)


@router.get("/summary")
async def summary(request: Request, archive: Viewer, filters: Annotated[Filters, Query()]):
    return await query(request, archive, filters, True)


@router.get("/status")
async def status(archive: Viewer):
    return archive.status()
