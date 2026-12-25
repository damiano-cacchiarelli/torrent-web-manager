"""Application diagnostics. No free-form request, response or exception data."""
import logging
import re
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import UTC, datetime
from threading import Lock
from time import monotonic
from typing import Literal, get_args
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.config import config

MESSAGES = {
    "started": "Service started",
    "stopped": "Service stopped",
    "configured": "Configuration loaded",
    "configuration_error": "Configuration unavailable",
    "initializing": "Initializing qBittorrent client",
    "connected": "Torrent list read succeeded",
    "received": "Add request received",
    "validated": "Link validated",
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


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    timestamp: str = Field(pattern=r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z$")
    severity: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    component: Literal["service", "client", "torrents", "tasks", "archive", "api"]
    operation: Literal["startup", "shutdown", "configuration", "connect", "archive", "unknown",
                       "list_torrents", "get_torrent", "add_torrent", "recheck_torrent", "stop_torrent",
                       "remove_torrent", "rename", "location_contents", "change_location", "list_tasks",
                       "create_task", "set_completion", "edit_task", "delete_task", "ping", "version",
                       "active_instance", "logs", "summary", "status"]
    operation_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    instance: str | None = Field(pattern="^" + INSTANCE + "$")
    outcome: str
    message: str
    duration_ms: int | None = None
    http_status: int | None = None
    dropped: int | None = None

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
    logger.log(getattr(logging, event.severity),
               "%s operation=%s operation_id=%s instance=%r outcome=%s duration_ms=%s http_status=%s",
               event.message, event.operation, event.operation_id, event.instance, event.outcome,
               event.duration_ms, event.http_status, extra={"event": event})


@dataclass
class Operation:
    instance: str | None
    id: str = field(default_factory=lambda: uuid4().hex)
    started: float = field(default_factory=monotonic)
    outcome: str | None = None
    expected_hash: str | None = None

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
        with self.lock:
            if len(self.pending) >= 1024:
                self.pending.pop(next(iter(self.pending)))
            self.pending[op.id] = op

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
        confirmed = []
        with self.lock:
            for op in candidates:
                if monotonic() - op.started > 3600:
                    self.pending.pop(op.id, None)
                elif op.expected_hash in hashes and self.pending.pop(op.id, None):
                    confirmed.append(op)
        for op in confirmed:
            op.emit("torrents", "add_torrent", "confirmed_presence")


def begin_request(request):
    name = request.query_params.get("client_name") if request.scope["path"].startswith("/api/torrents") else None
    instance = config.get_client_by_name(name)
    return Operation(instance.name if instance else None)
