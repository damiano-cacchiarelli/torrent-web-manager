"""Bulk preflight and restartable, serial dispatch for the single-process service."""
import logging
from pathlib import PurePosixPath, PureWindowsPath
from threading import Event, Thread

import qbittorrentapi as qbt
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from src.config import config
from src.services import bulk_storage as store
from src.services.client_manager import get_client
from src.services.log_events import Operation, current, make_event, report


def endpoint(instance):
    settings = config.get_client_by_name(instance)
    return f"{settings.host}:{settings.port}" if settings else None


def path_type(path):
    return PureWindowsPath if path and PureWindowsPath(path).drive else PurePosixPath


def valid_path(path, kind):
    return bool(path and kind(path).is_absolute() and ".." not in kind(path).parts
                and not any(ord(c) < 32 for c in path))


class Destination:
    """Cache only within a single preflight. Paths are always on the client host."""
    def __init__(self, client, path):
        self.client = client
        self.path = path
        self.directories = {}
        self.owners = {}
        self.parents = {}
        self.conflicts = set()

    def entries(self, directory):
        if directory not in self.directories:
            try:
                entries = self.client.list_directory(directory, include_files=True)
            except NotImplementedError:
                # Earlier clients have no directory listing. Still check selected files against each other.
                entries = []
            self.directories[directory] = {directory / entry.name: entry.kind for entry in entries}
        return self.directories[directory]

    def inspect(self, torrent):
        kind = path_type(torrent.save_path)
        if not valid_path(self.path, kind) or not valid_path(torrent.save_path, kind):
            return "invalid"
        target = kind(self.path)
        if torrent.progress < 1 and torrent.download_path and kind(torrent.download_path) != target:
            return "incompatible"
        if target != target.parent and self.entries(target.parent).get(target) == "file":
            return "invalid"
        changing = target != kind(torrent.save_path)
        files = self.client.get_files(torrent.hash)
        if not files:
            return "no_files"
        for file in files:
            relative = kind(file.name)
            if relative.anchor or ".." in relative.parts or not relative.parts:
                return "invalid"
            dest = target / relative
            owner = self.owners.setdefault(dest, torrent.hash)
            if owner != torrent.hash:
                self.conflicts.update((owner, torrent.hash))
            if dest in self.parents:
                self.conflicts.update(self.parents[dest] | {torrent.hash})
            for parent in relative.parents:
                if parent == kind("."):
                    break
                directory = target / parent
                self.parents.setdefault(directory, set()).add(torrent.hash)
                if directory in self.owners:
                    self.conflicts.update((self.owners[directory], torrent.hash))
            if changing and self.occupied(target, relative):
                return "conflict"
        if not changing:
            return "check"
        return "manual" if torrent.auto_tmm else "move"

    def occupied(self, directory, relative):
        for part in relative.parts:
            child = directory / part
            entry = self.entries(directory).get(child)
            if entry is None:
                return False
            if entry == "file":
                return True
            directory = child
        return True


def assess(torrent, item, action, destination):
    if not torrent or torrent.hash.lower() != item["hash"]:
        return "missing"
    if torrent.name != item["name"] or torrent.save_path != item["source"]:
        return "changed"
    if torrent.state_group in {"Moving", "Checking"}:
        return "busy"
    if action == "stop" and torrent.state_group == "Stopped":
        return "already_stopped"
    if action == "move":
        return destination.inspect(torrent)
    return action


def preview(instance, action, location, targets):
    client = get_client(instance)
    torrents = {torrent.hash.lower(): torrent for torrent in client.list_torrents()}
    destination = Destination(client, location)
    for item in targets:
        try:
            item["plan"] = assess(torrents.get(item["hash"]), item, action, destination)
        except (qbt.HTTP401Error, qbt.HTTP403Error):
            raise
        except qbt.HTTP4XXError:
            item["plan"] = "unavailable"
    for item in targets:
        if item["hash"] in destination.conflicts:
            item["plan"] = "conflict"
        plan = item["plan"]
        item["state"] = "queued" if plan in {"stop", "remove", "move", "manual", "check"} else plan
    return store.create(instance, endpoint(instance), action, location, targets)


def change(row, state):
    if not store.transition(row, state):
        return False
    if row.state != state:
        outcome = "pending" if state in store.PENDING else {
            "failed": "failed", "check_failed": "check_unconfirmed", "check_unconfirmed": "check_unconfirmed",
            "uncertain": "unknown", "stopped": "confirmed", "removed": "confirmed",
            "complete": "confirmed", "incomplete": "confirmed",
        }.get(state, "rejected")
        current.get().emit("torrents", "bulk_item", outcome)
    return True


def send(row, phase, call, *args):
    # Commit intent before the client write. From now on recovery is read-only for this phase.
    if change(row, phase):
        try:
            call(row.hash, *args)
        except (qbt.HTTP401Error, qbt.HTTP403Error):
            raise
        except (qbt.HTTP4XXError, NotImplementedError):
            store.transition(row, "check_failed" if phase == "checking" else "failed", expected=phase)
            current.get().emit("torrents", "bulk_item", "rejected")


def wait_for(row, uncertain="uncertain"):
    change(row, uncertain if row.polls >= 15 else row.state)


def step(client, group, row):
    torrent = client.get_torrent(row.hash, include_files=False)
    if row.state == "removing":
        return wait_for(row) if torrent else change(row, "removed")
    if row.state == "stopping":
        if torrent and torrent.state_group == "Stopped":
            return change(row, "stopped")
        return wait_for(row)
    if row.state == "queued":
        plan = assess(torrent, row, group.action, Destination(client, group.location))
        if plan != row.plan:
            return change(row, plan if plan not in {"manual", "move", "check"} else "changed")
        if plan == "stop":
            return send(row, "stopping", client.stop)
        if plan == "remove":
            return send(row, "removing", client.remove)
        if plan != "check":
            return send(row, "moving", client.set_location, group.location)
    if not torrent:
        return change(row, "missing")
    kind = path_type(group.location)
    if row.state == "moving" and torrent.state_group == "Moving":
        return
    if not torrent.save_path or kind(torrent.save_path) != kind(group.location):
        return wait_for(row) if row.state == "moving" else change(row, "changed")
    # qBittorrent may have begun checking as part of the move.
    if torrent.state_group == "Checking":
        if torrent.state in {"checkingDL", "checkingUP"}:
            if row.state != "verifying":
                change(row, "verifying")
        elif row.state not in {"verifying", "check_queued"}:
            change(row, "check_queued")
        return
    if torrent.state_group == "Moving":
        return change(row, "busy")
    if row.state in {"moving", "queued", "retry_check"}:
        return send(row, "checking", client.recheck)
    if row.state != "verifying":
        return wait_for(row, "check_unconfirmed")
    result = client.get_torrent(row.hash, include_files=True)
    if not result or not result.save_path or kind(result.save_path) != kind(group.location):
        return change(row, "changed")
    if result.state_group == "Checking":
        return
    if result.pieces_num and result.pieces_have is not None and result.pieces_have >= 0:
        return change(row, "complete" if result.pieces_have == result.pieces_num else "incomplete")
    change(row, "check_unconfirmed")


def advance(group):
    row = store.next_item(group.id)
    if not row:
        return
    token = current.set(Operation(group.instance, id=row.id, name="bulk_item"))
    try:
        if endpoint(group.instance) != group.endpoint:
            store.connection(group.id, "paused")
            return
        try:
            step(get_client(group.instance, bulk=True), group, row)
        except (qbt.HTTP401Error, qbt.HTTP403Error, qbt.LoginFailed):
            store.connection(group.id, "paused")
            return
        except (qbt.HTTP4XXError, NotImplementedError):
            change(row, {"queued": "failed", "retry_check": "check_failed",
                         "checking": "check_unconfirmed", "verifying": "check_unconfirmed",
                         "check_queued": "check_unconfirmed"}.get(row.state, "uncertain"))
        except (qbt.APIError, HTTPException):
            if group.state != "paused":
                report(make_event("torrents", "bulk_item", "unavailable", instance=group.instance,
                                  operation_id=row.id, level=logging.WARNING))
                store.connection(group.id, "paused")
            return
        if group.state == "paused":
            store.connection(group.id, "running")
    finally:
        current.reset(token)


class Worker:
    def __init__(self):
        self.stopping = Event()
        self.wake = Event()
        self.thread = Thread(target=self.run, name="bulk-torrents", daemon=True)

    def run(self):
        delay = 0
        while not self.stopping.is_set():
            self.wake.wait(delay)
            self.wake.clear()
            if self.stopping.is_set():
                break
            try:
                groups = store.active_groups()
                for group in groups:
                    if self.stopping.is_set():
                        return
                    advance(group)
                delay = .25 if any(group.state == "running" for group in groups) else 5
            except SQLAlchemyError:
                report(make_event("torrents", "bulk_item", "storage_error", level=logging.ERROR))
                delay = 10
            except Exception:
                # Keep the worker alive without logging private paths or client exceptions.
                report(make_event("torrents", "bulk_item", "unknown", level=logging.ERROR))
                delay = 5

    def stop(self):
        self.stopping.set()
        self.wake.set()
        self.thread.join(timeout=2)
