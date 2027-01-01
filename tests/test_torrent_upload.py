import hashlib
from tempfile import SpooledTemporaryFile
import unittest
from unittest.mock import Mock, patch

import qbittorrentapi
from fastapi.testclient import TestClient
from requests.exceptions import ReadTimeout

from live_profile import bencode
from src.api.torrent_upload import FILE_LIMIT, REQUEST_LIMIT
from src.clients.base_client import BaseTorrentClient, Torrent
from src.main import app

PARAMS = {"client_name": "Studio"}
INSPECT = "/api/torrents/inspect-file"
ADD = "/api/torrents/add-file"


def metainfo(version=1):
    info = {b"name": b"sample", b"piece length": 16384}
    if version != 2:
        info.update({b"length": 1, b"pieces": hashlib.sha1(b"a").digest()})
    if version != 1:
        info.update({b"meta version": 2, b"file tree": {
            b"sample": {b"": {b"length": 1, b"pieces root": hashlib.sha256(b"a").digest()}},
        }})
    data = bencode({b"info": info, b"announce": b"https://example.invalid/SECRET"})
    hashes = []
    if version != 2:
        hashes.append(hashlib.sha1(bencode(info)).hexdigest())
    if version != 1:
        hashes.append(hashlib.sha256(bencode(info)).hexdigest())
    return data, hashes


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.api = TestClient(app)
        self.client = Mock(spec=BaseTorrentClient)
        self.client.list_torrents.return_value = []
        self.client.add_torrent_file.return_value = "Ok."
        patcher = patch("src.api.torrents.get_client", return_value=self.client)
        self.get_client = patcher.start()
        self.addCleanup(patcher.stop)

    def post(self, url, data, name="local.torrent"):
        return self.api.post(url, params=PARAMS, data={"category": "Empty category"},
                             files={"file": (name, data, "application/octet-stream")})

    def test_category_details_and_creation(self):
        url = "/api/torrents/categories"
        self.client.list_categories.return_value = ["Media", "Media/Film"]
        rows = self.api.get(url + "/details", params=PARAMS).json()
        self.assertEqual(rows, [{"name": "Media", "count": 0, "has_subcategories": True},
                                {"name": "Media/Film", "count": 0, "has_subcategories": False}])
        self.assertEqual(self.api.post(url, params=PARAMS, json={"name": "Media"}).status_code, 409)
        self.client.create_category.assert_not_called()
        self.client.list_categories.side_effect = [[], ["New"]]
        result = self.api.post(url, params=PARAMS, json={"name": " New "})
        self.assertEqual(result.json()["outcome"], "confirmed")
        self.client.create_category.assert_called_once_with("New")

    def test_category_removal_validates_scope_and_count(self):
        url = "/api/torrents/categories/remove"
        self.client.list_categories.return_value = ["Media", "Media/Film"]
        self.client.list_torrents.return_value = [Torrent("a" * 40, "Film", 1, "pausedUP", category="Media/Film")]
        for name, count, status in [("Media\nMedia/Film", 0, 422), ("Media", 0, 409),
                                    ("Missing", 0, 404), ("Media/Film", 0, 409)]:
            response = self.api.post(url, params=PARAMS, json={"name": name, "expected_count": count})
            self.assertEqual(response.status_code, status, response.text)
        self.client.remove_category.assert_not_called()
        self.client.list_categories.side_effect = [["Media", "Media/Film"], ["Media"]]
        result = self.api.post(url, params=PARAMS, json={"name": "Media/Film", "expected_count": 1})
        self.assertEqual(result.json()["outcome"], "confirmed")
        self.client.remove_category.assert_called_once_with("Media/Film")
        self.client.remove.assert_not_called()

    def test_categories_and_inspection(self):
        self.client.list_categories.return_value = ["Empty category", "Linux"]
        response = self.api.get("/api/torrents/categories", params=PARAMS)
        self.assertEqual(response.json(), ["Empty category", "Linux"])
        self.get_client.reset_mock()
        for version in (1, 2, "hybrid"):
            data, hashes = metainfo(version)
            self.assertEqual(self.post(INSPECT, data).json(), {"hashes": hashes})
        self.get_client.assert_not_called()

    def test_bounded_upload_and_bad_metadata(self):
        data, _ = metainfo()
        cases = [
            (b"", "empty.torrent", 422),
            (b"plain text", "renamed.torrent", 422),
            (data + b"extra", "trailing.torrent", 422),
            (b"d4:infodee", "no-info.torrent", 422),
            (data, "wrong.txt", 422),
            (b"x" * (FILE_LIMIT + 1), "over.torrent", 413),
            (b"x" * (REQUEST_LIMIT + 1), "over-request.torrent", 413),
        ]
        for content, name, status in cases:
            with self.subTest(name=name):
                reply = self.post(ADD, content, name)
                self.assertEqual(reply.status_code, status, reply.text)
                self.assertNotIn(name, reply.text)
                self.assertNotIn("SECRET", reply.text)
        response = self.api.post(ADD, params=PARAMS, files=[
            ("file", ("one.torrent", data)), ("file", ("two.torrent", data)),
        ])
        self.assertEqual(response.status_code, 422)
        self.get_client.assert_not_called()

    def test_add_and_duplicate(self):
        data, hashes = metainfo("hybrid")
        response = self.post(ADD, data, "private-filename.torrent")
        self.assertEqual(response.json(), {"status": "ok", "outcome": "accepted", "hash": hashes[0]})
        self.assertIn("X-Operation-ID", response.headers)
        self.get_client.assert_called_with("Studio", bulk=True)
        self.client.add_torrent_file.assert_called_once_with(data, "Empty category")
        self.client.list_torrents.return_value = [
            Torrent(hashes[1][:40], "Sample", 0, "pausedDL", infohash_v2=hashes[1]),
        ]
        self.assertEqual(self.post(ADD, data).status_code, 409)
        self.assertEqual(self.client.add_torrent_file.call_count, 1)

    def test_spooled_files_close_on_success_and_failure(self):
        spools = []

        def spool(**kwargs):
            file = SpooledTemporaryFile(**kwargs)
            spools.append(file)
            return file

        data, _ = metainfo()
        comment = bencode(b"comment") + bencode(b"x" * (2 * 1024 * 1024))
        large_metadata = data[:-1] + comment + b"e"
        with patch("starlette.formparsers.SpooledTemporaryFile", side_effect=spool):
            self.assertEqual(self.post(ADD, large_metadata).status_code, 200)
            self.assertEqual(self.post(ADD, large_metadata + b"x").status_code, 422)
            unfinished = (b'--boundary\r\nContent-Disposition: form-data; name="file"; filename="test.torrent"'
                          b'\r\n\r\n' + large_metadata)
            response = self.api.post(ADD, params=PARAMS, content=unfinished,
                                     headers={"Content-Type": "multipart/form-data; boundary=boundary"})
            self.assertEqual(response.status_code, 422)
        self.assertEqual(len(spools), 3)
        self.assertTrue(all(file.closed for file in spools))

    def test_rejection_and_lost_response_are_redacted(self):
        data, _ = metainfo()
        timeout = qbittorrentapi.APIConnectionError("SECRET")
        timeout.__context__ = ReadTimeout()
        self.client.add_torrent_file.side_effect = ["Fails.", timeout]
        for status in [409, 504]:
            with self.assertLogs("src", level="INFO") as logs:
                reply = self.post(ADD, data, "SECRET.torrent")
            self.assertEqual(reply.status_code, status, reply.text)
            self.assertNotIn("SECRET", reply.text + "".join(logs.output))
        self.assertEqual(self.client.add_torrent_file.call_count, 2)
