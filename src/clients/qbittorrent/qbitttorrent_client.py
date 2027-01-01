import logging
from time import monotonic

import qbittorrentapi

from src.clients.base_client import BaseTorrentClient, DirectoryEntry, Torrent, TorrentFile
from src.services.log_events import ClientMethod, current


class BulkSession(qbittorrentapi.Client):
    def _request(self, *args, **kwargs):
        # The pinned wrapper retries even with _retries=0. Translate ambiguous errors
        # before its request manager can replay a write. Keep explicit auth handling.
        try:
            return super()._request(*args, **kwargs)
        except Exception as exc:
            if isinstance(exc, qbittorrentapi.APIError) and not isinstance(exc, qbittorrentapi.HTTP5XXError):
                raise
            raise qbittorrentapi.APIConnectionError("Unconfirmed client response.") from exc


class QBittorrentClient(BaseTorrentClient):
    def __init__(self, host: str, username: str, password: str, timeout=30, *, bulk=False):
        session = BulkSession if bulk else qbittorrentapi.Client
        self.client = session(
            host=host, username=username, password=password,
            REQUESTS_ARGS={"timeout": timeout, **({"allow_redirects": False} if bulk else {})},
            HTTPADAPTER_ARGS={"max_retries": 0} if bulk else None, FORCE_SCHEME_FROM_HOST=True,
            RAISE_NOTIMPLEMENTEDERROR_FOR_UNIMPLEMENTED_API_ENDPOINTS=True,
        )

    def _call(self, method: ClientMethod, *args, **kwargs):
        if method == "getDirectoryContent":
            call = self.client._post
            args = ("app", method, *args)
        else:
            call = getattr(self.client, method)
        op = current.get(None)
        if not op or not logging.getLogger("src.client").isEnabledFor(logging.DEBUG):
            return call(*args, **kwargs)
        started = monotonic()
        try:
            result = call(*args, **kwargs)
        except Exception:
            op.debug("client", "client_failed", method=method, started=started)
            raise
        metrics = {"torrent_count": len(result)} if method == "torrents_info" else {}
        op.debug("client", "client_returned", method=method, started=started, **metrics)
        return result

    @staticmethod
    def _torrent(data):
        def nonnegative(key):
            value = data.get(key, None)
            return value if type(value) is int and value >= 0 else None

        return Torrent(hash=data.hash, name=data.name, progress=data.progress,
                       state=data.state, category=data.category, save_path=data.save_path,
                       dlspeed=nonnegative("dlspeed") or 0, upspeed=nonnegative("upspeed") or 0,
                       added_on=nonnegative("added_on") or None, total_size=nonnegative("total_size"),
                       auto_tmm=data.get("auto_tmm", False), download_path=data.get("download_path", ""),
                       infohash_v1=data.get("infohash_v1", ""), infohash_v2=data.get("infohash_v2", ""))

    def list_torrents(self):
        return [self._torrent(data) for data in self._call("torrents_info")]

    def get_torrent(self, torrent_hash, *, include_files=True):
        results = self._call("torrents_info", torrent_hashes=torrent_hash)
        data = next((row for row in results if row.hash.lower() == torrent_hash.lower()), None)
        if data is None:
            return None
        torrent = self._torrent(data)
        if include_files:
            torrent.files = self.get_files(torrent_hash)
            properties = self._call("torrents_properties", torrent_hash)
            torrent.pieces_have = properties.get("pieces_have")
            torrent.pieces_num = properties.get("pieces_num")
        return torrent

    def add_torrent(self, magnet_or_url, category=None, save_path=None):
        return self._call("torrents_add", urls=magnet_or_url, category=category, save_path=save_path)

    def list_categories(self):
        return sorted(self._call("torrents_categories"), key=lambda name: (name.casefold(), name))

    def create_category(self, name):
        self._call("torrents_create_category", name=name, save_path="")

    def remove_category(self, name):
        self._call("torrents_remove_categories", categories=[name])

    def add_torrent_file(self, data, category=None):
        return self._call("torrents_add", torrent_files={"upload.torrent": data}, category=category)

    def get_files(self, torrent_hash):
        return [TorrentFile(index=f.index, name=f.name, size=f.size, progress=f.progress)
                for f in self._call("torrents_files", torrent_hash)]

    def rename_file(self, torrent_hash, file_index, new_name):
        file = next((f for f in self.get_files(torrent_hash) if f.index == file_index), None)
        if file is None:
            raise qbittorrentapi.HTTP404Error()
        self._call("torrents_rename_file", torrent_hash=torrent_hash, old_path=file.name, new_path=new_name)

    def rename_path(self, torrent_hash, old_path, new_path):
        self._call("torrents_rename_file", torrent_hash=torrent_hash, old_path=old_path, new_path=new_path)

    def rename_folder(self, torrent_hash, old_path, new_path):
        self._call("torrents_rename_folder", torrent_hash=torrent_hash, old_path=old_path, new_path=new_path)

    def rename_torrent(self, torrent_hash, new_name):
        self._call("torrents_rename", torrent_hash=torrent_hash, new_torrent_name=new_name)

    def recheck(self, torrent_hash):
        self._call("torrents_recheck", torrent_hashes=torrent_hash)

    def stop(self, torrent_hash):
        self._call("torrents_stop", torrent_hashes=torrent_hash)

    def remove(self, torrent_hash):
        self._call("torrents_delete", torrent_hashes=torrent_hash, delete_files=False)

    def set_location(self, torrent_hash, path):
        self._call("torrents_set_location", location=path, torrent_hashes=torrent_hash)

    def _directory_content(self, path, mode, *, metadata=False):
        data = {"dirPath": path.as_posix(), "mode": mode}
        if metadata:
            data["withMetadata"] = "true"
        # The pinned wrapper's public method does not accept mode.
        response = self._call("getDirectoryContent", data=data, version_introduced="2.11")
        try:
            entries = response.json()
        except ValueError as exc:
            raise qbittorrentapi.APIError("Invalid directory response.") from exc
        if not isinstance(entries, list):
            raise qbittorrentapi.APIError("Invalid directory response.")
        return entries

    def list_directory(self, path, *, include_files=False):
        path_type = type(path)
        if include_files:
            contents = self._directory_content(path, "all", metadata=True)
            if all(isinstance(item, dict) for item in contents):
                types = {"dir": "folder", "file": "file"}
                if any(not isinstance(item.get("name"), str) or item.get("type") not in types
                       for item in contents):
                    raise qbittorrentapi.APIError("Invalid directory entry.")
                return [DirectoryEntry(item["name"], types[item["type"]], item.get("size")) for item in contents]
        else:
            contents = []
        folders = self._directory_content(path, "dirs")
        if any(not isinstance(item, str) for item in (*folders, *contents)):
            raise qbittorrentapi.APIError("Invalid directory entry.")
        folder_paths = {path_type(folder) for folder in folders}
        entries = [DirectoryEntry(path_type(folder).name, "folder") for folder in folders]
        entries.extend(DirectoryEntry(path_type(item).name, "file") for item in contents
                       if path_type(item) not in folder_paths)
        return entries
