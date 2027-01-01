import ntpath
import re
import time
from collections import Counter
from collections.abc import Mapping
from pathlib import PurePosixPath, PureWindowsPath
from typing import Annotated, Literal

import qbittorrentapi
from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from src.api.torrent_upload import INVALID_FILE, torrent_upload
from src.services.client_manager import get_client
from src.services.log_events import current
from src.services.torrent_links import torrent_link_hash
from src.services.torrent_metainfo import torrent_file_hashes


async def identify_operation(request: Request):
    current.get().name = request.scope["route"].name


router = APIRouter(tags=["torrents"], dependencies=[Depends(identify_operation)])
TorrentHash = Annotated[str, Path(pattern=r"^(?:[a-fA-F0-9]{40}|[a-fA-F0-9]{64})$")]
ACCEPTED = {"status": "ok", "outcome": "accepted"}


def lookup(client, torrent_hash, *, files=False):
    torrent = client.get_torrent(torrent_hash, include_files=files)
    if torrent is None:
        raise HTTPException(404, "Torrent no longer exists on this instance.")
    return torrent


@router.get("")
def list_torrents(client_name: str, request: Request):
    torrents = get_client(client_name).list_torrents()
    request.app.state.observations.observe(client_name, torrents)
    return torrents


@router.get("/categories")
def list_categories(client_name: str):
    return get_client(client_name).list_categories()


def has_subcategories(name, categories):
    return any(other.startswith(name + "/") for other in categories)


@router.get("/categories/details")
def category_details(client_name: str):
    client = get_client(client_name)
    categories = client.list_categories()
    counts = Counter(torrent.category for torrent in client.list_torrents()) if categories else {}
    return [{"name": name, "count": counts.get(name, 0), "has_subcategories": has_subcategories(name, categories)}
            for name in categories]


class CategoryRequest(BaseModel):
    name: str

    def checked_name(self):
        # removeCategories interprets newlines as separators between categories.
        if not self.name.strip() or any(ord(char) < 32 or ord(char) == 127 for char in self.name):
            raise HTTPException(422, "Enter one valid category name.")
        return self.name


class CategoryRemoval(CategoryRequest):
    expected_count: int = Field(strict=True, ge=0)


def confirm_category(client, name, *, present):
    if (name in client.list_categories()) != present:
        current.get().outcome = "unknown"
        raise HTTPException(502, "Could not confirm the category change. Refresh the list before trying again.")
    current.get().outcome = "confirmed"
    return {"status": "ok", "outcome": "confirmed"}


@router.post("/categories")
def create_category(client_name: str, body: CategoryRequest):
    name = body.checked_name().strip()
    client = get_client(client_name, bulk=True)
    if name in client.list_categories():
        raise HTTPException(409, "This category already exists.")
    try:
        client.create_category(name)
    except qbittorrentapi.HTTP409Error:
        raise HTTPException(409, "qBittorrent could not create this category. Check the name.") from None
    return confirm_category(client, name, present=True)


@router.post("/categories/remove")
def remove_category(client_name: str, body: CategoryRemoval):
    name = body.checked_name()
    client = get_client(client_name, bulk=True)
    categories = client.list_categories()
    if name not in categories:
        raise HTTPException(404, "This category no longer exists.")
    if has_subcategories(name, categories):
        raise HTTPException(409, "Remove the subcategories first.")
    if sum(torrent.category == name for torrent in client.list_torrents()) != body.expected_count:
        raise HTTPException(409, "The torrent count changed. Review the category again.")
    client.remove_category(name)
    return confirm_category(client, name, present=False)


@router.get("/{torrent_hash}")
def get_torrent(torrent_hash: TorrentHash, client_name: str):
    return lookup(get_client(client_name), torrent_hash, files=True)


class AddRequest(BaseModel):
    magnet: str
    category: str | None = None


@router.post("/add")
def add_torrent(client_name: str, magnet: str | None = None, category: str | None = None,
                body: AddRequest | None = None):
    link = (body.magnet if body else magnet or "").strip()
    if body and body.category is not None:
        category = body.category
    try:
        expected_hash = torrent_link_hash(link)
    except ValueError:
        raise HTTPException(422, "Enter a valid magnet link or HTTP(S) torrent URL.") from None
    op = current.get()
    op.emit("torrents", "add_torrent", "validated")
    client = get_client(client_name, bulk=True)
    duplicate = expected_hash and client.get_torrent(expected_hash, include_files=False)
    begin_add(duplicate, expected_hash)
    return add_response(client.add_torrent(link, category), expected_hash, "link")


UPLOAD_BODY = {"requestBody": {"required": True, "content": {"multipart/form-data": {"schema": {
    "type": "object", "required": ["file"], "properties": {
        "file": {"type": "string", "format": "binary"}, "category": {"type": "string"},
    },
}}}}}


def file_hashes(data):
    try:
        return torrent_file_hashes(data)
    except ValueError:
        raise HTTPException(422, INVALID_FILE) from None


@router.post("/inspect-file", openapi_extra=UPLOAD_BODY)
async def inspect_torrent_file(request: Request):
    data, _ = await torrent_upload(request)
    return {"hashes": await run_in_threadpool(file_hashes, data)}


@router.post("/add-file", name="add_torrent", openapi_extra=UPLOAD_BODY)
async def add_torrent_file(request: Request, client_name: str):
    data, category = await torrent_upload(request)
    return await run_in_threadpool(forward_torrent_file, data, category, client_name)


def forward_torrent_file(data, category, client_name):
    hashes = file_hashes(data)
    op = current.get()
    op.emit("torrents", "add_torrent", "validated")
    client = get_client(client_name, bulk=True)
    # qBittorrent can expose a truncated v2 ID as its primary torrent hash.
    ids = {identity[:40] for identity in hashes}
    duplicate = any(
        ids.intersection(hash_value.lower()[:40] for hash_value in (
            torrent.hash, torrent.infohash_v1, torrent.infohash_v2,
        ) if hash_value)
        for torrent in client.list_torrents()
    )
    expected_hash = hashes[0][:40]
    begin_add(duplicate, expected_hash)
    return add_response(client.add_torrent_file(data, category), expected_hash, "file")


def begin_add(duplicate, expected_hash):
    op = current.get()
    if duplicate:
        op.debug("torrents", "duplicate_found")
        op.outcome = "duplicate"
        raise HTTPException(409, "This torrent is already on the instance.")
    op.debug("torrents", "duplicate_absent" if expected_hash else "duplicate_skipped")
    op.expected_hash = expected_hash
    op.emit("torrents", "add_torrent", "forwarding")


def add_response(result, expected_hash, source):
    op = current.get()
    op.emit("client", "add_torrent", "response")
    # Web API 2.14 returns counts and qBittorrent's torrent IDs for completed adds.
    keys = ("success_count", "pending_count", "failure_count")
    counts = [result.get(key) for key in keys] if isinstance(result, Mapping) else None
    if counts and all(type(count) is int and count >= 0 for count in counts):
        added, pending, rejected = counts
        op.debug("client", "add_counts", success_count=added, pending_count=pending, failure_count=rejected)
        if added or pending:
            ids = result.get("added_torrent_ids")
            if isinstance(ids, list) and len(ids) == 1 and isinstance(ids[0], str):
                if re.fullmatch(r"(?:[a-fA-F0-9]{40}|[a-fA-F0-9]{64})", ids[0]):
                    expected_hash = ids[0].lower()
            op.expected_hash = expected_hash
            op.outcome = "accepted_pending"
            return {**ACCEPTED, "hash": expected_hash}
        if rejected:
            result = "Fails."
    else:
        op.debug("client", "add_no_counts")
    if result == "Fails.":
        op.outcome = "rejected"
        raise HTTPException(409, f"qBittorrent rejected this {source}.")
    if result != "Ok.":
        op.outcome = "unknown"
        raise HTTPException(502, "Unrecognized add response. Refresh the list before retrying.")
    op.outcome = "accepted_pending"
    return {**ACCEPTED, "hash": expected_hash}


def request_check(client, torrent):
    if torrent.state_group == "Checking" or torrent.state == "queuedForChecking":
        raise HTTPException(409, "A check is already pending for this torrent.")
    if torrent.state == "moving":
        raise HTTPException(409, "Wait for qBittorrent to finish moving this torrent.")
    client.recheck(torrent.hash)
    current.get().outcome = "accepted"
    return ACCEPTED


@router.post("/{torrent_hash}/recheck")
def recheck_torrent(torrent_hash: TorrentHash, client_name: str):
    client = get_client(client_name)
    return request_check(client, lookup(client, torrent_hash))


def confirm_transfer(client, torrent_hash, *, expected_group):
    for attempt in range(12):
        if attempt:
            time.sleep(0.25)
        torrent = client.get_torrent(torrent_hash, include_files=False)
        if (torrent.state_group if torrent else None) == expected_group:
            current.get().outcome = "confirmed"
            return {"status": "ok", "outcome": "confirmed"}
    current.get().outcome = "pending"
    return {"status": "pending", "outcome": "pending"}


@router.post("/{torrent_hash}/stop")
def stop_torrent(torrent_hash: TorrentHash, client_name: str):
    client = get_client(client_name)
    torrent = lookup(client, torrent_hash)
    if torrent.state_group == "Stopped":
        current.get().outcome = "confirmed"
        return {"status": "ok", "outcome": "confirmed"}
    client.stop(torrent.hash)
    return confirm_transfer(client, torrent.hash, expected_group="Stopped")


@router.post("/{torrent_hash}/remove")
def remove_torrent(torrent_hash: TorrentHash, client_name: str):
    client = get_client(client_name)
    torrent = lookup(client, torrent_hash)
    client.remove(torrent.hash)
    return confirm_transfer(client, torrent.hash, expected_group=None)


class RenameRequest(BaseModel):
    kind: Literal["file", "folder"]
    old_path: str = Field(min_length=1)
    new_name: str = Field(min_length=1, max_length=255)
    file_index: int | None = Field(default=None, ge=0)


@router.post("/{torrent_hash}/rename")
def rename(torrent_hash: TorrentHash, client_name: str, change: RenameRequest):
    name = change.new_name
    if (not name.strip() or name in {".", ".."} or any(c in name for c in "/\\")
            or any(ord(c) < 32 for c in name)):
        raise HTTPException(422, "Choose one file or folder name without path separators.")
    client = get_client(client_name)
    torrent = lookup(client, torrent_hash, files=True)
    paths = {file.name: file.index for file in torrent.files}
    folders = {str(parent) for path in paths for parent in PurePosixPath(path).parents
               if str(parent) != "."}
    old = change.old_path
    if change.kind == "file":
        exists = old in paths and paths[old] == change.file_index
    else:
        exists = old in folders
    if not exists:
        raise HTTPException(409, "The selected path has changed. Refresh and select it again.")
    new = str(PurePosixPath(old).with_name(name))
    if PureWindowsPath(torrent.save_path).drive:
        if ntpath.isreserved(name):
            raise HTTPException(422, "Choose a valid file or folder name on the Windows client.")
        taken = {item.casefold() for item in (*paths, *folders) if item != old}
        collision = new.casefold() in taken
    else:
        collision = new in paths or new in folders
    if new == old or collision:
        raise HTTPException(409, "Choose a different, unused name in this folder.")
    if change.kind == "file":
        client.rename_path(torrent_hash, old, new)
    else:
        client.rename_folder(torrent_hash, old, new)
    current.get().outcome = "accepted"
    return {**ACCEPTED, "path": new}


class LocationRequest(BaseModel):
    current_path: str = Field(min_length=1)
    location: str = Field(min_length=1)


def location_path_type(save_path):
    return PureWindowsPath if save_path and PureWindowsPath(save_path).drive else PurePosixPath


def absolute_location(path_type, target):
    path = path_type(target)
    if not path.is_absolute() or ".." in path.parts or any(ord(c) < 32 for c in target):
        raise HTTPException(422, "Enter an absolute directory on the qBittorrent host.")
    return path


@router.get("/{torrent_hash}/location/contents")
def location_contents(torrent_hash: TorrentHash, client_name: str, path: str, include_files: bool = False):
    client = get_client(client_name)
    torrent = lookup(client, torrent_hash)
    path_type = location_path_type(torrent.save_path)
    directory = absolute_location(path_type, path.strip())
    entries = client.list_directory(directory, include_files=include_files)
    folders, files = [], []
    for entry in sorted(entries, key=lambda item: (item.name.casefold(), item.name)):
        if path_type(entry.name).parts != (entry.name,) or entry.name == "..":
            continue
        if entry.kind == "folder":
            folders.append({"name": entry.name, "path": (directory / entry.name).as_posix()})
        elif include_files:
            files.append({"name": entry.name, "size": entry.size})
    parents = [{"name": parent.name or parent.as_posix(), "path": parent.as_posix()}
               for parent in reversed(directory.parents)]
    return {"path": directory.as_posix(), "windows": path_type is PureWindowsPath,
            "parents": parents, "folders": folders, "files": files}


@router.post("/{torrent_hash}/location")
def change_location(torrent_hash: TorrentHash, client_name: str, change: LocationRequest):
    client = get_client(client_name)
    torrent = lookup(client, torrent_hash)
    path_type = location_path_type(torrent.save_path)
    target = change.location.strip()
    path = absolute_location(path_type, target)
    if path_type(change.current_path) != path_type(torrent.save_path):
        raise HTTPException(409, "The save path changed. Refresh and confirm the current location.")
    if torrent.state_group in {"Checking", "Moving"} or torrent.state == "queuedForChecking":
        raise HTTPException(409, "Wait for the current operation before changing location.")
    if torrent.download_path and path_type(torrent.download_path) != path and torrent.progress < 1:
        raise HTTPException(409, "This torrent uses a separate incomplete-download path. Review it in qBittorrent first.")
    changing = path != path_type(torrent.save_path)
    if changing:
        client.set_location(torrent_hash, target)
        for _ in range(12):
            torrent = lookup(client, torrent_hash)
            if path_type(torrent.save_path) == path and torrent.state != "moving":
                break
            time.sleep(0.25)
        else:
            current.get().outcome = "location_pending"
            return {"status": "pending", "outcome": "location_pending", "path": str(path),
                    "detail": "Waiting for qBittorrent to confirm the new location."}
    # An accepted move can start a check in qBittorrent itself.
    if torrent.state_group != "Checking" and torrent.state != "queuedForChecking":
        try:
            request_check(client, torrent)
        except qbittorrentapi.APIError:
            if not changing:
                raise
            current.get().outcome = "check_unconfirmed"
            return {"status": "uncertain", "outcome": "check_unconfirmed", "path": torrent.save_path,
                    "detail": "Location confirmed. Recheck submission could not be confirmed. Review the current state before retrying."}
    current.get().outcome = "accepted"
    return {**ACCEPTED, "path": torrent.save_path}
