import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath, PureWindowsPath
from unittest.mock import Mock, patch
from uuid import uuid4

import qbittorrentapi
from fastapi.testclient import TestClient
from requests.exceptions import ReadTimeout

from src.clients.base_client import BaseTorrentClient, DirectoryEntry, Torrent, TorrentFile, state_group
from src.clients.qbittorrent.qbitttorrent_client import QBittorrentClient
from src.config import ConfigurationError, Settings
from src.main import app
from src.services import task_storage

HASH = "a" * 40
Q = {"client_name": "Studio"}
MAGNET = "magnet:?xt=urn:btih:" + HASH


class ConfigTests(unittest.TestCase):
    def test_config_and_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            with self.assertRaises(ConfigurationError):
                Settings.load(path)
            template = ("- {name: Studio, host: http://localhost, type: QBITTORRENT, "
                        "username: user, password: '\u0024{TEST_TWM_PASSWORD}'}")
            with patch.dict(os.environ, TEST_TWM_PASSWORD="secret"):
                path.write_text("instances:\n" + template)
                cfg = Settings.load(path)
                self.assertEqual(cfg.instances[0].password.get_secret_value(), "secret")
                self.assertEqual(cfg.instances[0].name, "Studio")
                for contents in ["{}", "bad: [", "instances:\n" + template + "\n" + template,
                                 "instances:\n" + template.replace("localhost", "user:secret@localhost"),
                                 "instances:\n" + template.replace("Studio,", "Studio, timeout: 0,"),
                                 "instances:\n" + template.replace("TEST_TWM_PASSWORD", "TWM_ABSENT_VAR")]:
                    path.write_text(contents)
                    with self.assertRaises(ConfigurationError) as error:
                        Settings.load(path)
                    self.assertNotIn("secret", str(error.exception))


class TorrentTests(unittest.TestCase):
    def setUp(self):
        self.api = TestClient(app)
        self.client = Mock(spec=BaseTorrentClient)
        self.patch = patch("src.api.torrents.get_client", return_value=self.client)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.torrent = Torrent(HASH, "Album <live>", 1, "stoppedUP", "Music", "/library",
                               [TorrentFile(4, "Album/disc/one", 1, 1), TorrentFile(8, "Album/disc/two", 1, 1)])
        self.client.get_torrent.return_value = self.torrent
        self.endpoint = "/api/torrents/" + HASH

    def test_list_detail_and_missing(self):
        self.client.list_torrents.return_value = []
        self.assertEqual(self.api.get("/api/torrents", params=Q).json(), [])
        self.client.list_torrents.return_value = [self.torrent]
        self.assertEqual(self.api.get("/api/torrents", params=Q).json()[0]["state_group"], "Stopped")
        self.assertEqual(self.api.get(self.endpoint, params=Q).json()["files"][1]["index"], 8)
        self.client.get_torrent.return_value = None
        self.assertEqual(self.api.get(self.endpoint, params=Q).status_code, 404)
        self.assertEqual(self.api.post(self.endpoint + "/recheck", params=Q).status_code, 404)
        self.assertEqual(self.api.post("/api/torrents/all/recheck", params=Q).status_code, 422)
        self.client.recheck.assert_not_called()

    def test_list_transfer_rates_and_sort_fields(self):
        def row(**fields):
            data = Mock(state="stalledDL", category="", save_path="/test", progress=0.5, hash=HASH)
            data.name = "Sample"
            data.get.side_effect = fields.get
            return data

        adapter = QBittorrentClient.__new__(QBittorrentClient)
        with patch.object(adapter, "_call", return_value=[
            row(dlspeed=42, upspeed=17, added_on=1700000000, total_size=2**34, size=1), row(),
            row(dlspeed=None, upspeed=-5, added_on=0, total_size=-1),
            row(dlspeed="bad", upspeed=20, added_on="bad", total_size=0),
        ]) as call:
            self.client.list_torrents.side_effect = adapter.list_torrents
            result = self.api.get("/api/torrents", params=Q).json()
            call.assert_called_once_with("torrents_info")
        self.assertEqual([(t["dlspeed"], t["upspeed"]) for t in result],
                         [(42, 17), (0, 0), (0, 0), (0, 20)])
        self.assertEqual([(t["added_on"], t["total_size"]) for t in result],
                         [(1700000000, 2**34), (None, None), (None, None), (None, 0)])

    def test_add_contracts(self):
        self.client.get_torrent.return_value = None
        self.client.add_torrent.return_value = "Ok."
        result = self.api.post("/api/torrents/add", params={**Q, "magnet": MAGNET, "category": "Music"})
        self.assertEqual(result.json()["hash"], HASH)
        self.client.add_torrent.assert_called_with(MAGNET, "Music")
        url = "https://archive.example/file.torrent"
        self.assertEqual(self.api.post("/api/torrents/add", params=Q, json={"magnet": url}).status_code, 200)
        for bad in ["", "magnet:?xt=broken", "file:///tmp/file", "http://[", url + "\n" + url]:
            self.assertEqual(self.api.post("/api/torrents/add", params=Q, json={"magnet": bad}).status_code, 422)
        self.client.add_torrent.return_value = "Fails."
        self.assertEqual(self.api.post("/api/torrents/add", params=Q, json={"magnet": url}).status_code, 409)
        self.client.get_torrent.return_value = self.torrent
        self.assertEqual(self.api.post("/api/torrents/add", params=Q, json={"magnet": MAGNET}).status_code, 409)

    def test_error_contract(self):
        timeout = qbittorrentapi.APIConnectionError("hidden upstream URL")
        timeout.__context__ = ReadTimeout()
        for exc, status in [(qbittorrentapi.LoginFailed(), 502), (qbittorrentapi.APIConnectionError(), 503),
                            (qbittorrentapi.HTTP404Error(), 404), (qbittorrentapi.HTTP409Error(), 409),
                            (timeout, 504)]:
            self.client.list_torrents.side_effect = exc
            response = self.api.get("/api/torrents", params=Q)
            self.assertEqual(response.status_code, status)
            self.assertNotIn("hidden", response.text)

    def test_structured_add_contract(self):
        self.client.get_torrent.return_value = None
        url = "/api/torrents/add"
        added = dict(success_count=1, pending_count=0, failure_count=0, added_torrent_ids=[HASH])
        pending = dict(success_count=0, pending_count=1, failure_count=0, added_torrent_ids=[])
        failed = dict(success_count=0, pending_count=0, failure_count=1, added_torrent_ids=[])
        self.client.add_torrent.side_effect = [added, pending, failed, {"unrecognized": "private example"}]
        source = {"magnet": "https://archive.example/file.torrent"}
        self.assertEqual(self.api.post(url, params=Q, json=source).json(),
                         {"status": "ok", "outcome": "accepted", "hash": HASH})
        self.assertEqual(self.api.post(url, params=Q, json=source).json(),
                         {"status": "ok", "outcome": "accepted", "hash": None})
        self.assertEqual(self.api.post(url, params=Q, json=source).status_code, 409)
        unexpected = self.api.post(url, params=Q, json=source)
        self.assertEqual(unexpected.status_code, 502)
        self.assertNotIn("private example", unexpected.text)

    def test_recheck_targets_one_hash(self):
        self.assertEqual(self.api.post(self.endpoint + "/recheck", params=Q).json()["outcome"], "accepted")
        self.client.recheck.assert_called_once_with(HASH)
        self.client.get_torrent.return_value = Torrent(HASH, "", 0, "checkingDL")
        self.assertEqual(self.api.post(self.endpoint + "/recheck", params=Q).status_code, 409)
        self.assertEqual(state_group("alien"), "Other")

    @patch("src.api.torrents.time.sleep")
    def test_stop_confirms_paused_and_stopped_states(self, wait):
        running = Torrent(HASH, "Album", 1, "uploading")
        for state in ("pausedUP", "stoppedUP"):
            with self.subTest(state=state):
                self.client.stop.reset_mock()
                paused = Torrent(HASH, "Album", 1, state)
                self.client.get_torrent.side_effect = [running, running, paused, paused]
                url = self.endpoint + "/stop"
                self.assertEqual(self.api.post(url, params=Q).json()["outcome"], "confirmed")
                self.assertEqual(self.api.post(url, params=Q).json()["outcome"], "confirmed")
                self.client.stop.assert_called_once_with(HASH)
        wait.assert_called_with(0.25)

    @patch("src.api.torrents.time.sleep")
    def test_transfer_remains_pending_until_read_back(self, _wait):
        self.client.get_torrent.return_value = Torrent(HASH, "Album", 1, "uploading")
        for action in ("stop", "remove"):
            with self.subTest(action=action):
                self.assertEqual(self.api.post(self.endpoint + "/" + action, params=Q).json(),
                                 {"status": "pending", "outcome": "pending"})
                getattr(self.client, action).assert_called_once_with(HASH)

    def test_remove_targets_one_hash_and_preserves_files(self):
        self.client.get_torrent.side_effect = [self.torrent, None]
        result = self.api.post(self.endpoint + "/remove", params=Q)
        self.assertEqual(result.json()["outcome"], "confirmed")
        self.assertEqual(self.client.get_torrent.call_count, 2)
        self.client.remove.assert_called_once_with(HASH)
        adapter = object.__new__(QBittorrentClient)
        adapter.client = Mock()
        adapter.remove(HASH)
        adapter.client.torrents_delete.assert_called_once_with(torrent_hashes=HASH, delete_files=False)

    def test_transfer_rejections_and_missing_torrents(self):
        self.client.get_torrent.return_value = Torrent(HASH, "Album", 1, "uploading")
        for action, error, status in [("stop", qbittorrentapi.HTTP409Error(), 409),
                                      ("remove", qbittorrentapi.APIConnectionError(), 503)]:
            mutation = getattr(self.client, action)
            mutation.side_effect = error
            self.assertEqual(self.api.post(self.endpoint + "/" + action, params=Q).status_code, status)
            mutation.assert_called_once_with(HASH)
        self.client.get_torrent.return_value = None
        for action in ("stop", "remove"):
            self.assertEqual(self.api.post(self.endpoint + "/" + action, params=Q).status_code, 404)
            self.assertEqual(self.api.post("/api/torrents/all/" + action, params=Q).status_code, 422)
            getattr(self.client, action).assert_called_once_with(HASH)

    def test_rename_preconditions(self):
        url = self.endpoint + "/rename"
        change = dict(kind="file", old_path="Album/disc/one", file_index=4, new_name="new")
        for edit, code in [({"new_name": ""}, 422), ({"new_name": "../file"}, 422), ({"new_name": "one"}, 409),
                           ({"new_name": "two"}, 409), ({"file_index": 8}, 409), ({"old_path": "stale"}, 409)]:
            self.assertEqual(self.api.post(url, params=Q, json={**change, **edit}).status_code, code)
        self.client.rename_path.assert_not_called()
        self.assertEqual(self.api.post(url, params=Q, json=change).status_code, 200)
        self.client.rename_path.assert_called_once_with(HASH, "Album/disc/one", "Album/disc/new")
        self.assertEqual(self.api.post(url, params=Q, json=dict(kind="folder", old_path="Album/disc",
                                                                new_name="live")).status_code, 200)
        self.client.rename_folder.assert_called_once_with(HASH, "Album/disc", "Album/live")

    def test_location_must_be_confirmed_by_client(self):
        url = self.endpoint + "/location"
        change = {"current_path": "/library", "location": "/target"}
        for edit, code in [({"location": "relative/path"}, 422), ({"location": "/a/../b"}, 422),
                           ({"current_path": "/old"}, 409)]:
            self.assertEqual(self.api.post(url, params=Q, json={**change, **edit}).status_code, code)
        with patch("src.api.torrents.time.sleep"):
            result = self.api.post(url, params=Q, json=change)
        self.assertEqual(result.json()["outcome"], "location_pending")
        self.client.recheck.assert_not_called()
        self.client.get_torrent.side_effect = [self.torrent, Torrent(HASH, "", 1, "stoppedUP", save_path="/target")]
        self.assertEqual(self.api.post(url, params=Q, json=change).json()["outcome"], "accepted")
        self.client.recheck.assert_called_once_with(HASH)

    def test_location_contents_are_read_only(self):
        url = self.endpoint + "/location/contents"
        self.torrent.save_path = "D:/Media"
        self.client.list_directory.return_value = [
            DirectoryEntry("track #1.flac", "file", 100), DirectoryEntry("disc 2", "folder"),
            DirectoryEntry("disc 1", "folder"), DirectoryEntry("../outside", "folder"),
        ]
        result = self.api.get(url, params={**Q, "path": r"D:\Media\Album", "include_files": True})
        self.assertEqual(result.json(), {
            "path": "D:/Media/Album", "windows": True,
            "parents": [{"name": "D:/", "path": "D:/"}, {"name": "Media", "path": "D:/Media"}],
            "folders": [{"name": name, "path": f"D:/Media/Album/{name}"} for name in ("disc 1", "disc 2")],
            "files": [{"name": "track #1.flac", "size": 100}],
        })
        self.client.list_directory.assert_called_once_with(PureWindowsPath("D:/Media/Album"), include_files=True)
        self.client.list_directory.reset_mock()
        for invalid in ("relative", "D:/Media/../Other", "D:/a\x00b"):
            self.assertEqual(self.api.get(url, params={**Q, "path": invalid}).status_code, 422)
        self.client.list_directory.assert_not_called()
        self.client.list_directory.side_effect = qbittorrentapi.HTTP404Error()
        self.assertEqual(self.api.get(url, params={**Q, "path": "D:/Missing"}).status_code, 404)
        self.client.set_location.assert_not_called()
        self.client.recheck.assert_not_called()

    def test_metadata_and_missing_instance(self):
        self.patch.stop()
        with patch("src.services.client_manager.configuration_error", None):
            self.assertEqual(self.api.get("/api/torrents", params={"client_name": "absent-test-instance"}).status_code, 404)
        with patch("src.services.client_manager.configuration_error", "Check configuration."):
            self.assertEqual(self.api.get("/api/torrents", params=Q).status_code, 503)
        self.assertEqual(set(self.api.get("/api/instance").json()), {"status", "name", "detail"})

    def test_confirmed_location_but_failed_recheck(self):
        moved = Torrent(HASH, "Album", 0, "stoppedDL", save_path="/existing")
        self.client.get_torrent.side_effect = [self.torrent, moved]
        self.client.recheck.side_effect = qbittorrentapi.APIConnectionError()
        result = self.api.post(self.endpoint + "/location", params=Q,
                               json={"current_path": "/library", "location": "/existing"})
        self.assertEqual(result.json()["outcome"], "check_unconfirmed")
        self.assertEqual(result.json()["path"], "/existing")

    def test_windows_rename_and_location(self):
        self.torrent.save_path = "D:/media"
        for name in ["CON", "track:name", "Two"]:
            result = self.api.post(self.endpoint + "/rename", params=Q,
                                   json=dict(kind="file", old_path="Album/disc/one", file_index=4, new_name=name))
            self.assertIn(result.status_code, (409, 422))
        result = self.api.post(self.endpoint + "/location", params=Q,
                               json={"current_path": "D:/Media", "location": "d:/media/"})
        self.assertEqual(result.json()["outcome"], "accepted")
        self.client.set_location.assert_not_called()


class DirectoryAdapterTests(unittest.TestCase):
    def test_listing_uses_remote_types_on_both_api_versions(self):
        path = PurePosixPath("/downloads")
        client = QBittorrentClient("http://localhost", "test", "test")
        with patch.object(client.client, "_post") as post:
            post.return_value.json.return_value = [{"name": "sub", "type": "dir"},
                                                   {"name": "sample.mkv", "type": "file", "size": 20}]
            self.assertEqual(client.list_directory(path, include_files=True), [
                DirectoryEntry("sub", "folder"), DirectoryEntry("sample.mkv", "file", 20),
            ])
            self.assertEqual(post.call_args.kwargs["data"],
                             {"dirPath": "/downloads", "mode": "all", "withMetadata": "true"})
            post.reset_mock()
            post.side_effect = [Mock(**{"json.return_value": ["/downloads/sub", "/downloads/sample.mkv"]}),
                                Mock(**{"json.return_value": ["/downloads/sub"]})]
            self.assertEqual(client.list_directory(path, include_files=True),
                             [DirectoryEntry("sub", "folder"), DirectoryEntry("sample.mkv", "file")])
            self.assertEqual([call.kwargs["data"]["mode"] for call in post.call_args_list], ["all", "dirs"])


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "tasks.db"
        self.env = patch.dict(os.environ, TWM_TASK_DB=str(self.path))
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.restart)
        self.api = TestClient(app)

    @staticmethod
    def restart():
        if task_storage._engine is not None:
            task_storage._engine.dispose()
            task_storage._engine = None

    def test_round_trip_and_restart(self):
        self.path.touch()
        self.assertEqual(self.api.get("/api/tasks").json(), [])
        for category in ["Files", "Movies", "TV Series", "Music"]:
            body = {"title": " <sample> ", "category": category, "request_id": str(uuid4())}
            row = self.api.post("/api/tasks", json=body).json()
            self.assertFalse(row["completed"])
            self.assertEqual(row["title"], "<sample>")
            self.assertEqual(row, self.api.post("/api/tasks", json=body).json())
            for _ in range(2):
                self.assertTrue(self.api.patch("/api/tasks/" + row["id"], json={"completed": True}).json()["completed"])
        self.restart()
        rows = self.api.get("/api/tasks").json()
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["completed"] for row in rows))

    def test_validation_and_failed_write(self):
        for title, category in [("   ", "Music"), ("title", "Other")]:
            self.assertEqual(self.api.post("/api/tasks", json={"title": title, "category": category}).status_code, 422)
        self.assertEqual(self.api.patch("/api/tasks/" + str(uuid4()), json={"completed": True}).status_code, 404)
        self.restart()
        with patch.dict(os.environ, TWM_TASK_DB=str(self.path / "unwritable.db")):
            self.assertEqual(self.api.post("/api/tasks", json={"title": "Fail", "category": "Files"}).status_code, 503)
        self.assertEqual(self.api.get("/api/tasks").json(), [])

    def test_failed_insert_does_not_log_sql_parameters(self):
        self.assertEqual(self.api.get("/api/tasks").json(), [])
        with sqlite3.connect(self.path) as db:
            db.execute("""
                CREATE TRIGGER reject_insert BEFORE INSERT ON media_tasks_v1
                BEGIN SELECT RAISE(ABORT, 'insert blocked'); END
            """)
        db.close()

        with self.assertLogs("src.services.task_storage", "ERROR") as captured:
            response = self.api.post("/api/tasks", json={"title": "Private title", "category": "Files",
                                                         "magnet_links": [MAGNET]})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(len(captured.output), 1)
        self.assertIn("operation=create_task", captured.output[0])
        self.assertIn("sqlite_error=SQLITE_CONSTRAINT_TRIGGER", captured.output[0])
        self.assertNotIn("Private title", captured.output[0])
        self.assertNotIn(MAGNET, captured.output[0])
        self.assertEqual(self.api.get("/api/tasks").json(), [])

    def test_task_details_validation_and_create_retry(self):
        second = "magnet:?xt=urn:btmh:1220" + "b" * 64
        details = {"title": "Library", "category": "Files", "description": "<notes>\nLine 2",
                   "magnet_links": [MAGNET, second], "request_id": str(uuid4())}
        saved = self.api.post("/api/tasks", json=details)
        self.assertEqual(saved.status_code, 200)
        row = saved.json()
        self.assertEqual(row["description"], details["description"])
        self.assertEqual(row["magnet_links"], [MAGNET, second])
        self.assertEqual(self.api.post("/api/tasks", json=details).json(), row)
        for change in [{"description": "Different notes"}, {"magnet_links": [second, MAGNET]}]:
            self.assertEqual(self.api.post("/api/tasks", json={**details, **change}).status_code, 409)

        endpoint = "/api/tasks/" + row["id"]
        for invalid in ["https://example.test/file.torrent", "magnet:?xt=bad", "javascript:void(0)"]:
            with self.subTest(invalid=invalid):
                wrong = {**details, "magnet_links": [MAGNET, invalid]}
                self.assertEqual(self.api.put(endpoint, json=wrong).status_code, 422)
                self.assertEqual(self.api.post("/api/tasks", json=wrong).status_code, 422)
        self.assertEqual(self.api.get("/api/tasks").json(), [row])

    def test_upgrade_existing_tasks_and_persist_edits_and_deletion(self):
        task_id = str(uuid4())
        with sqlite3.connect(self.path) as db:
            db.execute("""
                CREATE TABLE media_tasks_v1 (
                    sequence INTEGER PRIMARY KEY, id VARCHAR(36) NOT NULL UNIQUE,
                    title VARCHAR(300) NOT NULL, category VARCHAR(12) NOT NULL, completed BOOLEAN NOT NULL
                )
            """)
            db.execute("INSERT INTO media_tasks_v1 VALUES (1, ?, 'Saved before upgrade', 'Music', 1)", (task_id,))
        db.close()

        endpoint = "/api/tasks/" + task_id
        original = {"id": task_id, "title": "Saved before upgrade", "category": "Music", "completed": True,
                    "description": "", "magnet_links": []}
        self.assertEqual(self.api.get("/api/tasks").json(), [original])
        details = {"title": "Updated task", "category": "Movies", "description": "Keep these notes",
                   "magnet_links": [MAGNET]}
        edited = {**original, **details}
        self.assertEqual(self.api.put(endpoint, json=details).json(), edited)
        self.assertEqual(self.api.patch(endpoint, json={"completed": False}).json(), {**edited, "completed": False})
        self.restart()
        self.assertEqual(self.api.get("/api/tasks").json(), [{**edited, "completed": False}])

        other = self.api.post("/api/tasks", json=details).json()
        self.assertEqual(self.api.delete(endpoint).json(), {"id": task_id})
        self.assertEqual(self.api.put(endpoint, json=details).status_code, 404)
        self.assertEqual(self.api.delete(endpoint).status_code, 404)
        self.restart()
        self.assertEqual(self.api.get("/api/tasks").json(), [other])

    def test_concurrent_creates(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda i: self.api.post("/api/tasks", json={"title": str(i), "category": "Files"}),
                                    range(10)))
        self.assertEqual(len({res.json()["id"] for res in results}), 10)
        self.assertEqual(len(self.api.get("/api/tasks").json()), 10)
