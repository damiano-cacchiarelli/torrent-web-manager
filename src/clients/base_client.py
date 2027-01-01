from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import PurePath
from typing import Literal


def state_group(state: str) -> str:
    groups = {
        "Error": {"error", "missingFiles"},
        "Checking": {"checkingDL", "checkingUP", "checkingResumeData", "queuedForChecking"},
        "Seeding": {"uploading", "stalledUP", "forcedUP"},
        "Downloading": {"downloading", "stalledDL", "forcedDL", "metaDL", "forcedMetaDL"},
        "Stopped": {"pausedDL", "pausedUP", "stoppedDL", "stoppedUP"},
        "Queued": {"queuedDL", "queuedUP"},
        "Moving": {"moving"},
    }
    return next((group for group, states in groups.items() if state in states), "Other")


@dataclass
class TorrentFile:
    index: int
    name: str
    size: int
    progress: float


@dataclass
class DirectoryEntry:
    name: str
    kind: Literal["folder", "file"]
    size: int | None = None


@dataclass
class Torrent:
    hash: str
    name: str
    progress: float
    state: str
    category: str | None = None
    save_path: str | None = None
    files: list[TorrentFile] = field(default_factory=list)
    auto_tmm: bool = False
    download_path: str = ""
    pieces_have: int | None = None
    pieces_num: int | None = None
    infohash_v1: str = ""
    infohash_v2: str = ""
    dlspeed: int = 0
    upspeed: int = 0
    added_on: int | None = None
    total_size: int | None = None
    state_group: str = field(init=False)

    def __post_init__(self):
        self.state_group = state_group(self.state)


class BaseTorrentClient(ABC):
    @abstractmethod
    def list_torrents(self) -> list[Torrent]: ...

    @abstractmethod
    def add_torrent(self, magnet_or_url: str, category=None, save_path=None): ...

    @abstractmethod
    def list_categories(self) -> list[str]: ...

    @abstractmethod
    def create_category(self, name: str) -> None: ...

    @abstractmethod
    def remove_category(self, name: str) -> None: ...

    @abstractmethod
    def add_torrent_file(self, data: bytes, category=None): ...

    @abstractmethod
    def get_files(self, torrent_hash: str) -> list[TorrentFile]: ...

    @abstractmethod
    def get_torrent(self, torrent_hash: str, *, include_files=True) -> Torrent | None: ...

    @abstractmethod
    def rename_file(self, torrent_hash: str, file_index: int, new_name: str): ...

    @abstractmethod
    def rename_path(self, torrent_hash: str, old_path: str, new_path: str): ...

    @abstractmethod
    def rename_folder(self, torrent_hash: str, old_path: str, new_path: str): ...

    @abstractmethod
    def rename_torrent(self, torrent_hash: str, new_name: str): ...

    @abstractmethod
    def set_location(self, torrent_hash: str, path: str): ...

    @abstractmethod
    def list_directory(self, path: PurePath, *, include_files: bool = False) -> list[DirectoryEntry]: ...

    @abstractmethod
    def recheck(self, torrent_hash: str): ...

    @abstractmethod
    def stop(self, torrent_hash: str): ...

    @abstractmethod
    def remove(self, torrent_hash: str): ...
