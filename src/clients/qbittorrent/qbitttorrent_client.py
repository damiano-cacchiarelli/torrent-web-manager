import qbittorrentapi
from typing import List

from src.clients.base_client import BaseTorrentClient, Torrent, TorrentFile


class QBittorrentClient(BaseTorrentClient):
    def __init__(self, host: str, username: str, password: str):
        self.client = qbittorrentapi.Client(
            host=host,
            username=username,
            password=password,
        )
        self.client.auth_log_in()

    def list_torrents(self) -> List[Torrent]:
        torrents = []
        for t in self.client.torrents_info():
            torrents.append(
                Torrent(
                    hash=t.hash,
                    name=t.name,
                    progress=t.progress,
                    state=t.state,
                    category=t.category,
                    save_path=t.save_path,
                )
            )
        return torrents

    def get_torrent(self, torrent_hash: str) -> Torrent | None:
        torrents = self.list_torrents()
        torrent_data = next((t for t in torrents if t.hash == torrent_hash), None)

        if not torrent_data:
            return None

        files_data = self.get_files(torrent_hash)
        torrent_data.files = files_data

        return torrent_data

    def add_torrent(self, magnet_or_url: str, category=None, save_path=None) -> None:
        self.client.torrents_add(
            urls=magnet_or_url,
            category=category,
            save_path=save_path,
        )

    def get_files(self, torrent_hash: str) -> List[TorrentFile]:
        files = []
        for f in self.client.torrents_files(torrent_hash):
            files.append(
                TorrentFile(
                    index=f.index,
                    name=f.name,
                    size=f.size,
                    progress=f.progress
                )
            )
        return files

    def rename_file(self, torrent_hash: str, file_index: int, new_name: str) -> None:
        self.client.torrents_rename_file(
            torrent_hash=torrent_hash,
            file_id=file_index,
            new_file_name=new_name,
        )

    def rename_torrent(self, torrent_hash: str, new_name: str) -> None:
        self.client.torrents_rename(
            torrent_hash=torrent_hash,
            new_torrent_name=new_name,
        )

    def recheck(self, torrent_hash: str) -> None:
        self.client.torrents_recheck(torrent_hash)
