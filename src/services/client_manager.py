import logging
from threading import local

from fastapi import HTTPException

from src.clients.base_client import BaseTorrentClient
from src.clients.qbittorrent.qbitttorrent_client import QBittorrentClient
from src.config import config, configuration_error

logger = logging.getLogger(__name__)

# requests.Session is reused within one worker thread. The wrapper renews expired sessions.
_workers = local()


def log_client_failure(operation, client_name, outcome, error=None):
    instance = config.get_client_by_name(client_name)
    logger.warning("qBittorrent operation failed operation=%s instance=%r outcome=%s error=%s",
                   operation, instance.name if instance else None, outcome,
                   type(error).__name__ if error else None)


def get_client(name: str) -> BaseTorrentClient:
    if configuration_error:
        raise HTTPException(503, configuration_error)
    instance = config.get_client_by_name(name)
    if instance is None:
        raise HTTPException(404, "Configured instance not found.")
    if not hasattr(_workers, "clients"):
        _workers.clients = {}
    if name not in _workers.clients:
        logger.debug("Initializing qBittorrent client instance=%r timeout_seconds=%s", instance.name, instance.timeout)
        _workers.clients[name] = QBittorrentClient(
            host=f"{instance.host}:{instance.port}", username=instance.username,
            password=instance.password.get_secret_value(), timeout=instance.timeout,
        )
    return _workers.clients[name]
