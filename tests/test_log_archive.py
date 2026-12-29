import io
import logging
import os
import tempfile
import threading
import time
import unittest
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import qbittorrentapi
from fastapi.testclient import TestClient
from requests.exceptions import ReadTimeout

from src.api.logs import Filters, newest, scan
from src.clients.base_client import Torrent
from src.clients.qbittorrent.qbitttorrent_client import QBittorrentClient
from src.config import Settings, config
from src.console_logging import _console
from src.main import app
from src.services.log_archive import Archive, Files, Policy, managed
from src.services.log_events import make_event

DAY = datetime(2026, 12, 21, 12, tzinfo=UTC)
Q = {"client_name": "Studio"}


def sample(days=0):
    with patch("src.services.log_events.utc_now", return_value=DAY + timedelta(days=days)):
        return make_event("service", "startup", "started")


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(patch.dict(os.environ, TWM_TASK_DB=str(self.root / "tasks.db")))
        self.logs = self.root / "logs"
        self.policy = Policy(self.logs, max_size=1000, viewer=True)
        self.enterContext(patch.dict(os.environ, TWM_LOG_FILE_ENABLED="false", TWM_LOG_VIEWER_ENABLED="false"))
        self.console = self.enterContext(patch.object(_console, "stream", io.StringIO()))
        logger = logging.getLogger("src")
        self.addCleanup(logger.setLevel, logger.level)
        self.addCleanup(setattr, logger, "propagate", logger.propagate)
        if _console not in logger.handlers:
            self.addCleanup(logger.removeHandler, _console)

    def test_defaults_and_independent_switches(self):
        for files, viewer in (("false", "true"), ("true", "false"), ("yes", "true")):
            with patch.dict(os.environ, TWM_LOG_FILE_ENABLED=files, TWM_LOG_VIEWER_ENABLED=viewer,
                            TWM_LOG_DIR=str(self.logs)), TestClient(app) as api:
                self.assertFalse(api.get("/api/version").json()["log_viewer_enabled"])
                self.assertEqual(api.get("/logs.html").status_code, 404)
                for path in ("", "/summary", "/status", "?limit=0"):
                    self.assertEqual(api.get("/api/logs" + path).status_code, 404)
                self.assertEqual(api.get("/api/ping").json(), {"pong": True})
                if files == "false":
                    self.assertFalse(self.logs.exists())
        self.assertIn("Service started", self.console.getvalue())
        self.assertIn("Service stopped", self.console.getvalue())

    def test_retention_and_restart(self):
        event = sample()
        size = len(event.model_dump_json().encode()) + 1
        policy = Policy(self.logs, max_size=size * 2, days=3, max_total=size * 3)
        self.logs.mkdir()
        foreign = ["notes.txt", "twm-2026-02-31-001.jsonl", "twm-2025-01-01-001.jsonl"]
        for name in foreign:
            (self.logs / name).write_bytes(b"keep")
        Files(policy).append(event)
        files = Files(policy)
        files.append(event)
        first = self.logs / "twm-2026-12-21-001.jsonl"
        self.assertEqual(first.stat().st_size, size * 2)
        files.append(event)
        second = self.logs / "twm-2026-12-21-002.jsonl"
        self.assertEqual(second.stat().st_size, size)
        files.append(sample(1))
        self.assertFalse(first.exists())
        self.assertTrue(second.exists())
        files.append(sample(3))
        self.assertFalse(second.exists())
        self.assertEqual([path.name for _, _, path, _ in managed(self.logs)],
                         ["twm-2026-12-22-001.jsonl", "twm-2026-12-24-001.jsonl"])
        for name in foreign:
            self.assertEqual((self.logs / name).read_bytes(), b"keep")

    def test_incomplete_tail_and_links(self):
        files = Files(self.policy)
        files.append(sample())
        first = managed(self.logs)[0][2]
        with first.open("ab") as stream:
            stream.write(b'{"unfinished":')
        os.link(first, self.root / "outside")
        self.assertFalse(managed(self.logs))
        (self.root / "outside").unlink()
        Files(self.policy).append(sample())
        self.assertEqual(len(managed(self.logs)), 2)
        self.assertEqual(scan(self.logs, Filters(), False, threading.Event())["total"], 2)
        data = b"one\ntwo\n" * 10000 + b"bad"
        self.assertEqual(list(newest(io.BytesIO(data), len(data))), [b"two", b"one"] * 10000)

    def test_stalled_share_saturation_and_recovery(self):
        archive = Archive(self.policy, capacity=2, retry=0.01)
        blocked, release = threading.Event(), threading.Event()
        real_append = archive.files.append
        failures = [PermissionError(), OSError(28, "disk full")]

        def append(event):
            blocked.set()
            release.wait(5)
            if failures:
                raise failures.pop(0)
            real_append(event)

        archive.files.append = append
        archive.thread.start()
        self.addCleanup(archive.stop)
        self.addCleanup(release.set)
        record = Mock(event=sample())
        archive.emit(record)
        self.assertTrue(blocked.wait(2))
        for _ in range(10):
            archive.emit(record)
        self.assertEqual(archive.status()["health"], "degraded")
        self.assertEqual(archive.dropped, 8)
        release.set()
        deadline = time.monotonic() + 3
        while archive.status()["health"] != "ok" and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(archive.status()["health"], "ok")
        self.assertEqual(archive.dropped, 10)
        archive.stop()
        events = scan(self.logs, Filters(), False, threading.Event())["items"]
        self.assertEqual(sum(event.dropped or 0 for event in events), 10)
        self.assertIn("recovered", [event.outcome for event in events])

    def test_stalled_writer_does_not_block_add_or_status(self):
        entered, release = threading.Event(), threading.Event()

        def wait_for_storage(files, event):
            entered.set()
            release.wait(5)

        with patch("src.main.Policy.load", return_value=self.policy), patch.object(Files, "append", wait_for_storage), \
                patch("src.api.torrents.get_client") as client, TestClient(app) as api:
            client.return_value.add_torrent.return_value = "Ok."
            try:
                self.assertTrue(entered.wait(2))
                result = api.post("/api/torrents/add", params=Q, json={"magnet": "https://example.test/SECRET"})
                self.assertEqual(result.status_code, 200)
                self.assertGreater(api.get("/api/logs/status").json()["queued"], 0)
                self.assertTrue(app.state.archive.writing_since)
            finally:
                release.set()

    def test_read_only_and_unavailable(self):
        with patch("src.main.Policy.load", return_value=self.policy), TestClient(app) as api:
            self.assertTrue(api.get("/api/version").json()["log_viewer_enabled"])
            self.assertEqual(api.get("/api/logs", params={"path": "../config.yaml"}).status_code, 422)
            self.assertEqual(api.get("/api/logs", params={"limit": 101}).status_code, 422)
            self.assertEqual(api.post("/api/logs").status_code, 405)
            with patch("src.api.logs.managed", side_effect=PermissionError("private")):
                response = api.get("/api/logs")
                self.assertEqual(response.status_code, 503)
                self.assertNotIn("private", response.text)
                self.assertEqual(api.get("/api/logs/status").status_code, 200)
            self.assertEqual(api.get("/api/logs?text=nomatch").json()["total"], 0)

    def test_investigation(self):
        instances = Settings.model_validate({"instances": [
            dict(name="Studio", type="QBITTORRENT", host="localhost", username="test", password="SECRET")
        ]}).instances
        self.enterContext(patch.object(config, "instances", instances))
        self.enterContext(patch("src.main.Policy.load", return_value=self.policy))
        client = self.enterContext(patch("src.api.torrents.get_client")).return_value
        timeout = qbittorrentapi.APIConnectionError("SECRET")
        timeout.__context__ = ReadTimeout("SECRET")
        client.add_torrent.side_effect = ["Ok.", "Ok.", "Fails.", timeout, {"SECRET": 1}, "Ok."]
        client.get_torrent.side_effect = [None, None, None, None, None, None, True]
        hashes = [str(i) * 40 for i in range(8)]
        ids = []
        with patch("src.services.log_events.utc_now", return_value=DAY), TestClient(app) as api:
            for index, digest in enumerate(hashes):
                link = "magnet:?xt=urn:btih:" + digest + "&dn=SECRET" if index < 7 else "magnet:SECRET"
                result = api.post("/api/torrents/add", params=Q, json={"magnet": link},
                                  headers={"Authorization": "Bearer SECRET", "Cookie": "key=SECRET"})
                ids.append(result.headers["X-Operation-ID"])
                self.assertEqual(result.status_code, [200, 200, 409, 504, 502, 200, 409, 422][index])
            client.list_torrents.return_value = [Torrent(hashes[0], "SECRET", 1, "stoppedUP")]
            for _ in range(2):
                self.assertEqual(api.get("/api/torrents", params=Q).status_code, 200)
            self.assertEqual(client.add_torrent.call_count, 6)
        self.assertGreater(len(managed(self.logs)), 2)
        with patch("src.services.log_events.utc_now", return_value=DAY + timedelta(days=3)), TestClient(app) as api:
            params = dict(start="2026-12-21T00:00:00Z", end="2026-12-22T00:00:00Z",
                          instance="Studio", operation="add_torrent")
            summary = api.get("/api/logs/summary", params=params).json()
            rows = []
            for offset in range(0, summary["total"], 3):
                response = api.get("/api/logs", params=dict(params, limit=3, offset=offset))
                self.assertEqual(response.headers["cache-control"], "no-store")
                page = response.json()
                self.assertEqual(page["counts"], summary["counts"])
                rows.extend(page["items"])
            self.assertEqual(Counter(row["severity"] for row in rows), Counter(summary["counts"]))
            self.assertEqual(len(set(ids)), 8)
            self.assertEqual([row["operation_id"] for row in rows if row["outcome"] == "received"], ids[::-1])
            self.assertEqual(rows[0]["outcome"], "confirmed_presence")
            self.assertIn("Studio", page["options"]["instance"])
            self.assertIn("received", page["options"]["outcome"])
            translated = dict(params, text="richiesta di aggiunta", text_outcomes="received")
            self.assertEqual(api.get("/api/logs", params=translated).json()["total"], 8)
            for index, outcome in enumerate(["confirmed_presence", "accepted_pending", "rejected", "timeout",
                                             "unknown", "accepted_pending", "duplicate", "invalid"]):
                selected = api.get("/api/logs", params={"operation_id": ids[index]}).json()["items"]
                self.assertEqual(selected[0]["outcome"], outcome)
                self.assertEqual(selected[-1]["outcome"], "received")
                if index >= 6:
                    self.assertNotIn("forwarding", [row["outcome"] for row in selected])
            combined = dict(params, component="torrents", severity="INFO", text="ACCEPTED", outcome="accepted_pending")
            self.assertEqual(api.get("/api/logs/summary", params=combined).json()["total"], 3)
        self.check_secrets()

    def test_info_omits_call_details_and_metrics(self):
        upstream = self.enterContext(patch("qbittorrentapi.Client")).return_value
        upstream.torrents_info.return_value = []
        upstream.torrents_add.return_value = dict(success_count=1, pending_count=0, failure_count=0)
        adapter = QBittorrentClient("localhost", "test", "SECRET")
        with patch.dict(os.environ, TWM_LOG_LEVEL="INFO"), patch("src.main.Policy.load", return_value=self.policy), \
                patch("src.api.torrents.get_client", return_value=adapter), TestClient(app) as api:
            response = api.post("/api/torrents/add", params=Q, json={"magnet": "magnet:?xt=urn:btih:" + "0" * 40})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(api.get("/api/torrents", params=Q).status_code, 200)
        events = scan(self.logs, Filters(), False, threading.Event())["items"][::-1]
        self.assertEqual([event.outcome for event in events if event.operation == "add_torrent"],
                         ["received", "validated", "forwarding", "response", "accepted_pending"])
        self.assertTrue(all(event.severity != "DEBUG" for event in events))
        for marker in ("client_method", "metrics", "success_count", "Archive retention"):
            self.assertNotIn(marker, self.console.getvalue() + "".join(e.model_dump_json() for e in events))
        self.check_secrets()

    def test_debug_add_and_confirmation(self):
        instances = Settings.model_validate({"instances": [
            dict(name="Studio", type="QBITTORRENT", host="localhost", username="test", password="SECRET")
        ]}).instances
        self.enterContext(patch.object(config, "instances", instances))
        self.enterContext(patch.dict(os.environ, TWM_LOG_LEVEL="DEBUG"))
        self.enterContext(patch("src.main.Policy.load", return_value=self.policy))
        upstream = self.enterContext(patch("qbittorrentapi.Client")).return_value
        adapter = QBittorrentClient("localhost", "test", "SECRET")
        self.enterContext(patch("src.api.torrents.get_client", return_value=adapter))
        digest = "0" * 40
        body = {"magnet": "magnet:?xt=urn:btih:" + digest + "&dn=SECRET"}
        row = Mock(hash=digest, progress=1, state="stoppedUP", category="SECRET", save_path="SECRET")
        row.name = "SECRET"
        row.get.side_effect = lambda key, default: default
        counts = dict(success_count=0, pending_count=1, failure_count=0)
        upstream.torrents_add.side_effect = [dict(counts, private="SECRET"), "Ok.",
                                             qbittorrentapi.APIConnectionError("SECRET")]
        upstream.torrents_info.side_effect = [[], [], [row], [row], [], []]
        with TestClient(app) as api:
            response = api.post("/api/torrents/add", params=Q, json=body)
            self.assertEqual(response.status_code, 200)
            operation_id = response.headers["X-Operation-ID"]
            for _ in range(2):
                self.assertEqual(api.get("/api/torrents", params=Q).status_code, 200)
            self.assertEqual(api.post("/api/torrents/add", params=Q, json=body).status_code, 409)
            pending = api.post("/api/torrents/add", params=Q, json=body)
            pending_id = pending.headers["X-Operation-ID"]
            app.state.observations.pending[pending_id].started -= 3601
            self.assertEqual(api.get("/api/torrents", params=Q).status_code, 200)
            failed = api.post("/api/torrents/add", params=Q, json={"magnet": "https://example.test/SECRET"})
            self.assertEqual(failed.status_code, 503)
            self.assertEqual(upstream.torrents_add.call_count, 3)
            self.assertEqual(upstream.torrents_info.call_count, 6)
        events = scan(self.logs, Filters(severity="DEBUG"), False, threading.Event())["items"][::-1]
        self.assertTrue(all(event.duration_ms >= 0 for event in events))
        add = [event for event in events if event.operation_id == operation_id]
        self.assertTrue(all(event.operation == "add_torrent" for event in add))
        self.assertEqual([event.outcome for event in add], [
            "client_returned", "duplicate_absent", "client_returned", "add_counts",
            "observation_miss", "observation_match"])
        self.assertEqual(add[0].metrics, {"torrent_count": 0})
        self.assertEqual(add[2].client_method, "torrents_add")
        self.assertEqual(add[3].metrics, counts)
        self.assertEqual([event.metrics for event in add[4:]], [{"attempt": 1}, {"attempt": 2}])
        self.assertEqual([event.metrics["torrent_count"] for event in events
                          if event.operation == "list_torrents"], [0, 1, 0])
        outcomes = {event.outcome: event for event in events}
        self.assertEqual(outcomes["observation_expired"].operation_id, pending_id)
        self.assertEqual(outcomes["client_failed"].client_method, "torrents_add")
        self.assertIn("add_no_counts", outcomes)
        self.assertIn("duplicate_found", outcomes)
        self.assertIn("duplicate_skipped", outcomes)
        self.assertIn("pending_count=1", self.console.getvalue())
        self.check_secrets()

    def test_debug_archive_does_not_log_its_own_reads_or_writes(self):
        with patch.dict(os.environ, TWM_LOG_LEVEL="DEBUG"), patch("src.main.Policy.load", return_value=self.policy), \
                TestClient(app) as api:
            deadline = time.monotonic() + 3
            while api.get("/api/logs/summary").json()["total"] < 2:
                self.assertLess(time.monotonic(), deadline)
                time.sleep(0.01)
            self.assertEqual(api.get("/api/logs?text=SECRET").json()["total"], 0)
            self.assertEqual(api.get("/api/logs").json()["total"], 2)
        self.assertEqual(scan(self.logs, Filters(), False, threading.Event())["total"], 3)
        output = self.console.getvalue()
        self.assertIn("Archive file opened reason=initial", output)
        self.assertIn("Archive retention expired=0 over_budget=0", output)
        self.assertRegex(output, r"operation=logs outcome=completed duration_ms=\d+ matches=0")
        self.assertIn("operation=summary outcome=completed", output)
        self.check_secrets()

    def check_secrets(self):
        output = self.console.getvalue() + "".join(path.read_text() for path in self.logs.iterdir())
        for secret in ("SECRET", "magnet:", "Authorization", "Cookie", "https://", "0000000000" * 4):
            self.assertNotIn(secret, output)

    def test_redaction_at_info_and_debug(self):
        for level in ("INFO", "DEBUG"):
            with patch.dict(os.environ, TWM_LOG_LEVEL=level), patch("src.main.Policy.load", return_value=self.policy), \
                    TestClient(app) as api:
                with patch("src.api.torrents.get_client", side_effect=RuntimeError("SECRET")):
                    result = api.post("/api/torrents/add", params={"client_name": "SECRET",
                                      "magnet": "https://example.test/SECRET"})
                    self.assertEqual(result.status_code, 500)
                api.post("/api/tasks", json={"description": "SECRET"})
                api.post("/api/torrents/add", json={"magnet": ["SECRET"]})
                self.assertNotIn("SECRET", api.get("/api/logs").text)
            self.check_secrets()
