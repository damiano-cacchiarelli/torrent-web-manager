import qbittorrentapi

from src.clients.base_client import BaseTorrentClient, Torrent, TorrentFile


class QBittorrentClient(BaseTorrentClient):
    def __init__(self, host: str, username: str, password: str, timeout=30):
        self.client = qbittorrentapi.Client(
            host=host, username=username, password=password,
            REQUESTS_ARGS={"timeout": timeout}, FORCE_SCHEME_FROM_HOST=True,
            RAISE_NOTIMPLEMENTEDERROR_FOR_UNIMPLEMENTED_API_ENDPOINTS=True,
        )

    @staticmethod
    def _torrent(data):
        return Torrent(hash=data.hash, name=data.name, progress=data.progress,
                       state=data.state, category=data.category, save_path=data.save_path,
                       auto_tmm=data.get("auto_tmm", False), download_path=data.get("download_path", ""),
                       infohash_v1=data.get("infohash_v1", ""), infohash_v2=data.get("infohash_v2", ""))

    def list_torrents(self):
        return [self._torrent(data) for data in self.client.torrents_info()]

    def get_torrent(self, torrent_hash, *, include_files=True):
        results = self.client.torrents_info(torrent_hashes=torrent_hash)
        data = next((row for row in results if row.hash.lower() == torrent_hash.lower()), None)
        if data is None:
            return None
        torrent = self._torrent(data)
        if include_files:
            torrent.files = self.get_files(torrent_hash)
            properties = self.client.torrents_properties(torrent_hash)
            torrent.pieces_have = properties.get("pieces_have")
            torrent.pieces_num = properties.get("pieces_num")
        return torrent

    def add_torrent(self, magnet_or_url, category=None, save_path=None):
        return self.client.torrents_add(urls=magnet_or_url, category=category, save_path=save_path)

    def get_files(self, torrent_hash):
        return [TorrentFile(index=f.index, name=f.name, size=f.size, progress=f.progress)
                for f in self.client.torrents_files(torrent_hash)]

    def rename_file(self, torrent_hash, file_index, new_name):
        file = next((f for f in self.get_files(torrent_hash) if f.index == file_index), None)
        if file is None:
            raise qbittorrentapi.HTTP404Error()
        self.client.torrents_rename_file(torrent_hash=torrent_hash, old_path=file.name, new_path=new_name)

    def rename_path(self, torrent_hash, old_path, new_path):
        self.client.torrents_rename_file(torrent_hash=torrent_hash, old_path=old_path, new_path=new_path)

    def rename_folder(self, torrent_hash, old_path, new_path):
        self.client.torrents_rename_folder(torrent_hash=torrent_hash, old_path=old_path, new_path=new_path)

    def rename_torrent(self, torrent_hash, new_name):
        self.client.torrents_rename(torrent_hash=torrent_hash, new_torrent_name=new_name)

    def recheck(self, torrent_hash):
        self.client.torrents_recheck(torrent_hashes=torrent_hash)

    def set_location(self, torrent_hash, path):
        self.client.torrents_set_location(location=path, torrent_hashes=torrent_hash)
