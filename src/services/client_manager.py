import logging
from threading import local

from fastapi import HTTPException

from src.clients.base_client import BaseTorrentClient
from src.clients.qbittorrent.qbitttorrent_client import QBittorrentClient
from src.config import config, configuration_error
from src.services.log_events import make_event, report

# requests.Session is reused within one worker thread. The wrapper renews expired sessions.
_workers = local()


def get_client(name: str, *, bulk=False) -> BaseTorrentClient:
    if configuration_error:
        raise HTTPException(503, configuration_error)
    instance = config.get_client_by_name(name)
    if instance is None:
        raise HTTPException(404, "Configured instance not found.")
    if not hasattr(_workers, "clients"):
        _workers.clients = {}
    key = (name, bulk)
    if key not in _workers.clients:
        report(make_event("client", "connect", "initializing", instance=instance.name, level=logging.DEBUG))
        _workers.clients[key] = QBittorrentClient(
            host=f"{instance.host}:{instance.port}", username=instance.username,
            password=instance.password.get_secret_value(), timeout=instance.timeout, bulk=bulk,
        )
    return _workers.clients[key]
