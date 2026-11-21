import base64
import ntpath
import re
import time
from pathlib import PurePosixPath, PureWindowsPath
from typing import Annotated, Literal
from urllib.parse import parse_qs, urlsplit

import qbittorrentapi
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field

from src.services.client_manager import get_client

router = APIRouter(tags=["torrents"])
TorrentHash = Annotated[str, Path(pattern=r"^(?:[a-fA-F0-9]{40}|[a-fA-F0-9]{64})$")]
ACCEPTED = {"status": "ok", "outcome": "accepted"}


def lookup(client, torrent_hash, *, files=False):
    torrent = client.get_torrent(torrent_hash, include_files=files)
    if torrent is None:
        raise HTTPException(404, "Torrent no longer exists on this instance.")
    return torrent


def link_hash(link):
    invalid = HTTPException(422, "Enter a valid magnet link or HTTP(S) torrent URL.")
    if not link or any(c.isspace() or ord(c) < 32 for c in link):
        raise invalid
    try:
        url = urlsplit(link)
        if url.scheme in {"http", "https"} and url.hostname:
            _ = url.port
            return None
    except ValueError:
        raise invalid from None
    if url.scheme == "magnet":
        for topic in parse_qs(url.query).get("xt", []):
            kind, _, digest = topic.lower().rpartition(":")
            if kind == "urn:btih":
                if re.fullmatch("[a-f0-9]{40}", digest):
                    return digest
                if re.fullmatch("[a-z2-7]{32}", digest):
                    return base64.b32decode(digest.upper()).hex()
            if kind == "urn:btmh" and re.fullmatch("1220[a-f0-9]{64}", digest):
                return digest[4:]
    raise invalid


@router.get("")
def list_torrents(client_name: str):
    return get_client(client_name).list_torrents()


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
    expected_hash = link_hash(link)
    client = get_client(client_name)
    if expected_hash and client.get_torrent(expected_hash, include_files=False):
        raise HTTPException(409, "This torrent is already on the instance.")
    result = client.add_torrent(link, category)
    if result == "Fails.":
        raise HTTPException(409, "qBittorrent rejected this link.")
    if result != "Ok.":
        raise HTTPException(502, "Unrecognized add response. Refresh the list before retrying.")
    return {**ACCEPTED, "hash": expected_hash}


def request_check(client, torrent):
    if torrent.state_group == "Checking" or torrent.state == "queuedForChecking":
        raise HTTPException(409, "A check is already pending for this torrent.")
    if torrent.state == "moving":
        raise HTTPException(409, "Wait for qBittorrent to finish moving this torrent.")
    client.recheck(torrent.hash)
    return ACCEPTED


@router.post("/{torrent_hash}/recheck")
def recheck_torrent(torrent_hash: TorrentHash, client_name: str):
    client = get_client(client_name)
    return request_check(client, lookup(client, torrent_hash))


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
    return {**ACCEPTED, "path": new}


class LocationRequest(BaseModel):
    current_path: str = Field(min_length=1)
    location: str = Field(min_length=1)


@router.post("/{torrent_hash}/location")
def change_location(torrent_hash: TorrentHash, client_name: str, change: LocationRequest):
    client = get_client(client_name)
    torrent = lookup(client, torrent_hash)
    path_type = PureWindowsPath if PureWindowsPath(torrent.save_path).drive else PurePosixPath
    target = change.location.strip()
    path = path_type(target)
    if not path.is_absolute() or ".." in path.parts or any(ord(c) < 32 for c in target):
        raise HTTPException(422, "Enter an absolute directory on the qBittorrent host.")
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
            return {"status": "pending", "outcome": "location_pending", "path": str(path),
                    "detail": "Waiting for qBittorrent to confirm the new location."}
    # An accepted move can start a check in qBittorrent itself.
    if torrent.state_group != "Checking" and torrent.state != "queuedForChecking":
        try:
            request_check(client, torrent)
        except qbittorrentapi.APIError:
            if not changing:
                raise
            return {"status": "uncertain", "outcome": "check_unconfirmed", "path": torrent.save_path,
                    "detail": "Location confirmed. Recheck submission could not be confirmed. Review the current state before retrying."}
    return {**ACCEPTED, "path": torrent.save_path}
