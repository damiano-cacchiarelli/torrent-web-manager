import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

import qbittorrentapi as qbt
from fastapi.testclient import TestClient
from requests.exceptions import ReadTimeout

from src.clients.base_client import BaseTorrentClient, DirectoryEntry, Torrent, TorrentFile
from src.clients.qbittorrent.qbitttorrent_client import BulkSession
from src.main import app
from src.services import bulk, bulk_storage as store

API = "/api/torrents/bulk"
FIRST, SECOND = "a" * 40, "b" * 40


class BulkTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.enterContext(patch.object(store, "database", return_value=Path(directory.name) / "queue.sqlite3"))
        self.enterContext(patch.object(store, "_engine", None))
        self.addCleanup(self.restart)
        self.api = TestClient(app)
        self.client = Mock(spec=BaseTorrentClient)
        self.enterContext(patch.object(bulk, "get_client", return_value=self.client))
        self.enterContext(patch.object(bulk, "endpoint", return_value="test"))
        self.rows = {key: Torrent(key, name, 1, "uploading", save_path="/old", pieces_have=1, pieces_num=1)
                     for key, name in [(FIRST, "One"), (SECOND, "Two")]}
        self.client.list_torrents.side_effect = lambda: list(self.rows.values())
        self.client.get_torrent.side_effect = lambda key, **kwargs: self.rows.get(key)
        self.client.get_files.side_effect = lambda key: [TorrentFile(0, key + ".iso", 1, 1)]
        self.client.list_directory.return_value = []

    def restart(self):
        if store._engine:
            store._engine.dispose()
            store._engine = None

    def preview(self, action="move", keys=(FIRST, SECOND)):
        body = {"action": action, "location": "/target",
                "items": [{"hash": k, "name": self.rows[k].name, "source": self.rows[k].save_path} for k in keys]}
        response = self.api.post(API+"/preview", params={"client_name": "Studio"}, json=body)
        self.assertEqual(response.status_code, 200, response.text)
        self.key = response.json()["id"]
        return response.json()

    def post(self, action="submit", expected=200):
        response = self.api.post(f"{API}/{self.key}/{action}", params={"client_name": "Studio"}, json={"attempt": 1})
        self.assertEqual(response.status_code, expected, response.text)
        return response.json()

    def advance(self, times=1):
        for _ in range(times):
            for group in store.active_groups():
                bulk.advance(group)
        return store.status("Studio", self.key)

    def test_move_recovery_auto_check_and_at_target(self):
        self.rows[SECOND].save_path = "/target"
        self.assertEqual(self.preview()["items"][1]["plan"], "check")
        self.post()
        self.advance()
        self.restart()
        self.rows[FIRST] = replace(self.rows[FIRST], state="moving", save_path="/target")
        self.advance(20)
        self.client.recheck.assert_not_called()
        self.rows[FIRST] = replace(self.rows[FIRST], state="checkingUP")
        self.advance()
        self.rows[FIRST] = replace(self.rows[FIRST], state="uploading")
        self.advance(2)
        self.client.recheck.assert_called_once_with(SECOND)
        self.client.set_location.assert_called_once_with(FIRST, "/target")
        self.restart()
        result = self.advance(18)
        self.assertEqual(result["counts"], {"complete": 1, "check_unconfirmed": 1})
        self.assertEqual(self.post("retry")["state"], "finished")
        self.client.recheck.assert_called_once_with(SECOND)

    def test_stop_disconnect_while_sending_and_duplicate(self):
        self.rows[SECOND] = replace(self.rows[SECOND], state="pausedUP")
        self.preview("stop")
        self.post()
        self.client.stop.side_effect = qbt.APIConnectionError()
        self.assertEqual(self.advance()["state"], "paused")
        self.post()
        self.restart()
        self.rows[FIRST] = replace(self.rows[FIRST], state="stoppedUP")
        self.assertEqual(self.advance()["counts"], {"stopped": 1, "already_stopped": 1})
        self.client.stop.assert_called_once_with(FIRST)
        self.assertEqual(self.api.get(API+"/"+self.key, params={"client_name":"Other"}).status_code, 404)

    def test_remove_cancel_and_missing(self):
        self.preview("remove")
        self.post()
        self.advance()
        self.post("cancel")
        self.rows.pop(FIRST)
        self.assertEqual(self.advance()["counts"], {"removed":1, "cancelled":1})
        self.client.remove.assert_called_once_with(FIRST)
        self.preview("remove", (SECOND,))
        self.rows.clear()
        self.post()
        self.assertEqual(self.advance()["counts"], {"missing":1})
        self.client.remove.assert_called_once_with(FIRST)

    def test_preflight_and_changed_source(self):
        self.rows[SECOND].progress = .3
        self.rows[SECOND].download_path = "/incomplete"
        self.client.list_directory.side_effect = lambda path, **kw: (
            [DirectoryEntry(FIRST+".iso", "file")] if str(path) == "/target" else [])
        self.assertEqual(self.preview()["counts"], {"conflict":1, "incompatible":1})
        self.client.list_directory.side_effect = None
        self.assertEqual(self.post()["state"], "finished")
        self.preview()
        self.post()
        self.rows[FIRST].save_path = "/changed"
        self.assertEqual(self.advance()["counts"], {"changed":1, "incompatible":1})
        self.client.set_location.assert_not_called()

    def test_peer_collision_and_invalid_directory(self):
        self.client.get_files.side_effect = lambda key: [TorrentFile(0, "same", 1, 1)]
        self.assertEqual(self.preview()["counts"], {"conflict":2})
        self.client.get_files.side_effect = lambda key: [
            TorrentFile(0, "same" if key == FIRST else "same/sub", 1, 1)]
        self.assertEqual(self.preview()["counts"], {"conflict":2})
        self.client.list_directory.return_value = [DirectoryEntry("target","file")]
        self.assertEqual(self.preview()["counts"], {"invalid":2})

    def test_rejected_check_retries_check_only(self):
        self.preview("move", (FIRST,))
        self.post()
        self.advance()
        self.rows[FIRST].save_path = "/target"
        self.client.recheck.side_effect = qbt.HTTP409Error()
        self.assertEqual(self.advance()["counts"], {"check_failed":1})
        self.client.recheck.side_effect = None
        self.post("retry")
        self.advance()
        self.rows[FIRST] = replace(self.rows[FIRST], state="checkingDL")
        self.advance()
        self.rows[FIRST] = replace(self.rows[FIRST], state="stoppedDL", pieces_have=0)
        self.assertEqual(self.advance()["counts"], {"incomplete":1})
        self.client.set_location.assert_called_once()
        self.assertEqual(self.client.recheck.call_count, 2)

    def test_partial_failure_retry_and_no_replay_after_timeout(self):
        self.preview("remove")
        self.post()
        self.client.remove.side_effect = [qbt.HTTP409Error(), qbt.APIConnectionError(), None]
        self.assertEqual(self.advance(2)["state"], "paused")
        self.restart()
        self.assertEqual(self.advance(18)["counts"], {"failed":1, "uncertain":1})
        self.post("retry")
        self.post("retry")
        self.advance()
        self.rows.pop(FIRST)
        self.assertEqual(self.advance()["counts"], {"removed":1, "uncertain":1})
        self.assertEqual([c.args[0] for c in self.client.remove.call_args_list], [FIRST, SECOND, FIRST])

    def test_connection_loss_before_dispatch_blocks_queue(self):
        self.preview("stop")
        self.post()
        with patch.object(self.client, "get_torrent", side_effect=qbt.APIConnectionError()):
            self.assertEqual(self.advance(2)["state"], "paused")
        self.client.stop.assert_not_called()
        self.preview("remove")
        self.post(expected=409)
        self.assertEqual(self.api.get(API, params={"client_name":"Studio"}).json()[0]["state"], "paused")

    def test_transport_timeout_is_not_replayed(self):
        session = BulkSession(host="http://127.0.0.1:1", FORCE_SCHEME_FROM_HOST=True)
        with patch.object(session, "_is_endpoint_supported_for_version", return_value=True), \
                patch.object(qbt.Client, "_request", side_effect=ReadTimeout()) as send:
            with self.assertRaises(qbt.APIConnectionError):
                session._request_manager("post", "torrents", "setLocation")
            send.assert_called_once()

    def test_move_cancel_during_dispatch_and_queued_check(self):
        self.preview()
        self.post()
        self.client.set_location.side_effect = qbt.APIConnectionError()
        self.advance()
        self.post("cancel")
        self.restart()
        self.rows[FIRST] = replace(self.rows[FIRST], save_path="/target", state="queuedForChecking")
        self.advance()
        self.rows[FIRST] = replace(self.rows[FIRST], state="checkingUP")
        self.advance()
        self.rows[FIRST] = replace(self.rows[FIRST], state="uploading")
        self.assertEqual(self.advance()["counts"], {"complete": 1, "cancelled": 1})
        self.client.set_location.assert_called_once_with(FIRST, "/target")
        self.client.recheck.assert_not_called()

    def test_confirmation_does_not_expand_and_revalidates_conflicts(self):
        self.rows[FIRST] = replace(self.rows[FIRST], state="moving")
        self.assertEqual(self.preview()["counts"], {"busy": 1, "queued": 1})
        self.rows[FIRST] = replace(self.rows[FIRST], state="uploading")
        self.client.list_directory.return_value = [DirectoryEntry(SECOND + ".iso", "file")]
        self.post()
        self.assertEqual(self.advance()["counts"], {"busy": 1, "conflict": 1})
        self.client.set_location.assert_not_called()

    def test_stale_preview_and_duplicate_hash_cannot_dispatch(self):
        self.preview()
        with patch.object(store, "time", return_value=2**34):
            self.post(expected=409)
        item = {"hash": FIRST, "name": "One", "source": "/old"}
        for body in [{"action": "remove", "items": [item, dict(item, hash=FIRST.upper())]},
                     {"action": "move", "items": [item], "location": "/tmp/../other"},
                     {"action": "remove", "items": [dict(item, hash="all")]}]:
            response = self.api.post(API+"/preview", params={"client_name": "Studio"}, json=body)
            self.assertEqual(response.status_code, 422)
        self.assertFalse(store.active_groups())
