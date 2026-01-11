from fastapi import HTTPException, status

from src.clients.qbittorrent.qbitttorrent_client import QBittorrentClient
from src.clients.base_client import BaseTorrentClient
from src.config import TorrentClientType
from src.config import config


def get_client(name: str) -> BaseTorrentClient:
    client = config.get_client_by_name(name)

    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client '{name}' not found",
        )
    
    # Add here new clients -> TODO: improve clients creation #

    if client.type == TorrentClientType.QBITTORRENT:
        return QBittorrentClient(
            host=f"{client.host}:{client.port}",
            username=client.username,
            password=client.password.get_secret_value() if client.password else "",
        )
    
    # --------------- #
    
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Unsupported torrent client type: {client.type}",
    )
