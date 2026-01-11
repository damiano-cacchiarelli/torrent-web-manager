from abc import ABC, abstractmethod
from typing import List, Optional, Dict


class TorrentFile:
    def __init__(self, index: int, name: str, size: int, progress: float):
        self.index = index
        self.name = name
        self.size = size
        self.progress = progress


class Torrent:
    def __init__(
        self,
        hash: str,
        name: str,
        progress: float,
        state: str,
        category: Optional[str] = None,
        save_path: Optional[str] = None,
        files: List[TorrentFile] = [],
    ):
        self.hash = hash
        self.name = name
        self.progress = progress
        self.state = state
        self.category = category
        self.save_path = save_path
        self.files = files



class BaseTorrentClient(ABC):
    """Abstract interface for any torrent client"""

    @abstractmethod
    def list_torrents(self) -> List[Torrent]:
        pass

    @abstractmethod
    def add_torrent(
        self,
        magnet_or_url: str,
        category: Optional[str] = None,
        save_path: Optional[str] = None,
    ) -> None:
        pass

    @abstractmethod
    def get_files(self, torrent_hash: str) -> List[TorrentFile]:
        pass

    @abstractmethod
    def get_torrent(self, torrent_hash: str) -> Optional[Torrent]:
        pass

    @abstractmethod
    def rename_file(
        self,
        torrent_hash: str,
        file_index: int,
        new_name: str,
    ) -> None:
        pass

    @abstractmethod
    def rename_torrent(
        self,
        torrent_hash: str,
        new_name: str,
    ) -> None:
        pass

    @abstractmethod
    def recheck(self, torrent_hash: str) -> None:
        pass
