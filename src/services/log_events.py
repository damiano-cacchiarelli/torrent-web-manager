"""Application diagnostics. No free-form request, response or exception data."""
import logging
import re
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import UTC, datetime
from threading import Lock
from time import monotonic
from typing import Annotated, Literal, get_args
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.config import config

MESSAGES = {
    "started": "Service started",
    "stopped": "Service stopped",
    "configured": "Configuration loaded",
    "configuration_error": "Configuration unavailable",
    "initializing": "Initializing qBittorrent client",
    "client_returned": "qBittorrent call returned",
    "client_failed": "qBittorrent call failed",
    "duplicate_found": "Duplicate check found a match",
    "duplicate_absent": "Duplicate check found no match",
    "duplicate_skipped": "Duplicate check skipped (no hash)",
    "add_counts": "qBittorrent add counts",
    "add_no_counts": "No valid add counts in response",
    "observation_miss": "Torrent absent from subsequent list",
    "observation_match": "Torrent matched in subsequent list",
    "observation_expired": "Confirmation window expired",
    "observation_evicted": "Confirmation tracking capacity reached",
    "connected": "Torrent list read succeeded",
    "received": "Add request received",
    "validated": "Torrent source validated",
    "forwarding": "Calling qBittorrent add",
    "response": "Add response received",
    "duplicate": "Torrent already present",
    "invalid": "Invalid input",
    "rejected": "Request rejected",
    "accepted_pending": "Add accepted, awaiting confirmation",
    "confirmed_presence": "Torrent found in a subsequent list",
    "unknown": "Outcome unknown",
    "timeout": "Client timed out",
    "not_found": "Resource not found",
    "access_denied": "Access denied",
    "unsupported": "Operation unsupported",
    "unavailable": "Service unavailable",
    "storage_error": "Task storage unavailable",
    "accepted": "Operation accepted",
    "confirmed": "Operation confirmed",
    "pending": "Operation pending",
    "location_pending": "Waiting for location",
    "check_unconfirmed": "Check submission unconfirmed",
    "success": "Request succeeded",
    "failed": "Request failed",
    "recovered": "Archive available again",
    "gap": "Archive events lost",
}

LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
INSTANCE = r"[\w .()-]{1,100}"
ClientMethod = Literal["torrents_info", "torrents_properties", "torrents_files", "torrents_add",
                       "torrents_rename_file", "torrents_rename_folder", "torrents_rename",
                       "torrents_recheck", "torrents_stop", "torrents_delete", "torrents_set_location",
                       "getDirectoryContent", "torrents_categories", "torrents_create_category",
                       "torrents_remove_categories"]
Metric = Literal["torrent_count", "success_count", "pending_count", "failure_count", "attempt"]
Count = Annotated[int, Field(ge=0)]


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    timestamp: str = Field(pattern=r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z$")
    severity: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    component: Literal["service", "client", "torrents", "tasks", "archive", "api"]
    operation: Literal["startup", "shutdown", "configuration", "connect", "archive", "unknown",
                       "list_torrents", "list_categories", "category_details", "create_category",
                       "remove_category", "inspect_torrent_file", "get_torrent",
                       "add_torrent", "recheck_torrent", "stop_torrent",
                       "remove_torrent", "rename", "location_contents", "change_location", "list_tasks",
                       "create_task", "set_completion", "edit_task", "delete_task", "ping", "version",
                       "active_instance", "logs", "summary", "status", "bulk_preview", "bulk_submit",
                       "bulk_cancel", "bulk_retry", "bulk_status", "bulk_history", "bulk_item"]
    operation_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    instance: str | None = Field(pattern="^" + INSTANCE + "$")
    outcome: str
    message: str
    duration_ms: int | None = None
    http_status: int | None = None
    dropped: int | None = None
    client_method: ClientMethod | None = Field(default=None, exclude_if=lambda value: value is None)
    metrics: dict[Metric, Count] | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode="after")
    def known_message(self):
        if MESSAGES.get(self.outcome) != self.message:
            raise ValueError("Unrecognized diagnostic")
        return self


OPERATIONS = set(get_args(Event.model_fields["operation"].annotation))


def utc_now():
    return datetime.now(UTC)


def make_event(component, operation, outcome, *, level=logging.INFO, operation_id=None, instance=None, **fields):
    if operation not in OPERATIONS:
        operation = "unknown"
    return Event(timestamp=utc_now().isoformat(timespec="microseconds").replace("+00:00", "Z"),
                 severity=logging.getLevelName(level), component=component, operation=operation,
                 operation_id=operation_id or uuid4().hex,
                 instance=instance if instance and re.fullmatch(INSTANCE, instance) else None,
                 outcome=outcome, message=MESSAGES[outcome], **fields)


def report(event):
    logger = logging.getLogger("src." + event.component)
    details = f" client_method={event.client_method}" if event.client_method else ""
    if event.metrics:
        details += "".join(f" {key}={value}" for key, value in event.metrics.items())
    logger.log(getattr(logging, event.severity),
               "%s operation=%s operation_id=%s instance=%r outcome=%s duration_ms=%s http_status=%s%s",
               event.message, event.operation, event.operation_id, event.instance, event.outcome,
               event.duration_ms, event.http_status, details, extra={"event": event})


@dataclass
class Operation:
    instance: str | None
    id: str = field(default_factory=lambda: uuid4().hex)
    started: float = field(default_factory=monotonic)
    outcome: str | None = None
    expected_hash: str | None = None
    name: str = "unknown"
    attempts: int = 0

    def debug(self, component, outcome, *, method=None, started=None, **metrics):
        if logging.getLogger("src." + component).isEnabledFor(logging.DEBUG):
            elapsed = monotonic() - (self.started if started is None else started)
            report(make_event(component, self.name, outcome, level=logging.DEBUG, operation_id=self.id,
                              instance=self.instance, duration_ms=round(elapsed * 1000),
                              client_method=method, metrics=metrics or None))

    def emit(self, component, name, outcome, status=None, level=logging.INFO):
        report(make_event(component, name, outcome, level=level, operation_id=self.id,
                          instance=self.instance, duration_ms=round((monotonic() - self.started) * 1000),
                          http_status=status))


current = ContextVar[Operation]("operation")


class Observations:
    """Bound the lifetime and number of in-memory correlations. Never store links."""
    def __init__(self):
        self.lock = Lock()
        self.pending = {}
        self.connected = set()

    def remember(self, op):
        if not op.instance or not op.expected_hash:
            return
        evicted = None
        with self.lock:
            if len(self.pending) >= 1024:
                evicted = self.pending.pop(next(iter(self.pending)))
            self.pending[op.id] = op
        if evicted:
            evicted.debug("torrents", "observation_evicted", attempt=evicted.attempts)

    def disconnect(self, instance):
        with self.lock:
            self.connected.discard(instance)

    def observe(self, instance, torrents):
        with self.lock:
            first = instance not in self.connected
            self.connected.add(instance)
            candidates = [op for op in self.pending.values() if op.instance == instance]
        if first:
            current.get().emit("client", "connect", "connected")
        if not candidates:
            return
        hashes = {value.lower() for torrent in torrents
                  for value in (torrent.hash, torrent.infohash_v1, torrent.infohash_v2) if value}
        results = []
        with self.lock:
            for op in candidates:
                if op.id not in self.pending:
                    continue
                if monotonic() - op.started > 3600:
                    outcome = "observation_expired"
                else:
                    op.attempts += 1
                    outcome = "observation_match" if op.expected_hash in hashes else "observation_miss"
                if outcome != "observation_miss":
                    del self.pending[op.id]
                results.append((op, outcome, op.attempts))
        for op, outcome, attempt in results:
            op.debug("torrents", outcome, attempt=attempt)
            if outcome == "observation_match":
                op.emit("torrents", "add_torrent", "confirmed_presence")


def begin_request(request):
    name = request.query_params.get("client_name") if request.scope["path"].startswith("/api/torrents") else None
    instance = config.get_client_by_name(name)
    return Operation(instance.name if instance else None)
