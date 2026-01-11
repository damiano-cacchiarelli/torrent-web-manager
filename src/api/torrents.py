from fastapi import APIRouter, Query
from src.services.client_manager import get_client

router = APIRouter(tags=["torrents"])


@router.get("")
def list_torrents(client_name: str):
    client = get_client(client_name)
    return client.list_torrents()


@router.get("/{torrent_hash}")
def get_torrent(torrent_hash: str, client_name: str):
    client = get_client(client_name)
    return client.get_torrent(torrent_hash)


@router.post("/add")
def add_torrent(client_name: str, magnet: str, category: str | None = None):
    client = get_client(client_name)
    client.add_torrent(magnet, category)
    return {"status": "ok"}


@router.post("/{torrent_hash}/recheck")
def recheck_torrent(torrent_hash: str, client_name: str = Query(...)):
    client = get_client(client_name)
    client.recheck(torrent_hash)
    return {"status": "ok"}
