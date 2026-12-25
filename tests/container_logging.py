"""Run twice via stdin in disposable containers sharing only /logs. See docs/development/testing.md."""
import os
import sys
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import qbittorrentapi
import requests
import uvicorn
from requests.exceptions import ReadTimeout

from src.clients.base_client import Torrent
from src.config import Settings, config
from src.main import app
from src.services.log_archive import Policy

day = datetime(2026, 12, 21, 12, tzinfo=UTC)
seed = sys.argv[1] == "seed"
assert seed or sys.argv[1] == "check"
assert os.geteuid() == os.getegid() == 10001
root = Path("/logs")
if seed:
    assert not list(root.iterdir()), "Use an empty test volume"
    (root / "unrelated.txt").write_text("keep")
else:
    assert (root / "unrelated.txt").read_text() == "keep"
    assert len(list(root.glob("twm-2026-12-21-*.jsonl"))) > 2

config.instances = Settings.model_validate({"instances": [
    dict(name="Studio", type="QBITTORRENT", host="localhost", username="test", password="SECRET")
]}).instances
client = Mock()
timeout = qbittorrentapi.APIConnectionError("SECRET")
timeout.__context__ = ReadTimeout("SECRET")
client.add_torrent.side_effect = ["Ok.", "Ok.", "Fails.", timeout, {"SECRET": 1}, "Ok."]
client.get_torrent.side_effect = [None] * 6 + [True]
client.list_torrents.return_value = [Torrent("a" * 40, "SECRET", 1, "stoppedUP")]
base = "http://127.0.0.1:8000/api/"
server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8000))

with patch("src.services.log_events.utc_now", return_value=day if seed else day + timedelta(days=3)), \
        patch("src.main.configuration_error", None), patch("src.api.torrents.get_client", return_value=client), \
        patch("src.main.Policy.load", return_value=Policy(root, max_size=1024, viewer=True)):
    worker = threading.Thread(target=server.run, daemon=True)
    worker.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        assert server.started
        assert requests.get(base + "version", timeout=5).json()["log_viewer_enabled"]
        viewer = requests.get("http://127.0.0.1:8000/logs.html", timeout=5)
        viewer.raise_for_status()
        assert "/assets/logs-" in viewer.text
        assert viewer.headers["Cache-Control"] == "no-store"
        if seed:
            for digit, code in zip("abcdef01", [200, 200, 409, 504, 502, 200, 409, 422], strict=True):
                digest = digit * 40 if digit != "1" else "invalid"
                link = "magnet:?xt=urn:btih:" + digest + "&dn=SECRET"
                result = requests.post(base + "torrents/add", params={"client_name": "Studio", "magnet": link},
                                       headers={"Authorization": "Bearer SECRET", "Cookie": "key=SECRET"}, timeout=5)
                assert result.status_code == code
            for _ in range(2):
                requests.get(base + "torrents", params={"client_name": "Studio"}, timeout=5).raise_for_status()
            assert client.add_torrent.call_count == 6
        else:
            params = dict(start="2026-12-21T00:00:00Z", end="2026-12-22T00:00:00Z",
                          instance="Studio", operation="add_torrent", limit=100)
            result = requests.get(base + "logs", params=params, timeout=5)
            result.raise_for_status()
            page = result.json()
            assert page["total"] == len(page["items"])
            if os.getenv("TWM_LOG_LEVEL") == "DEBUG":
                assert page["counts"]["DEBUG"] > 0
            rows = [row for row in page["items"] if row["severity"] != "DEBUG"]
            ids = [row["operation_id"] for row in rows if row["outcome"] == "received"]
            assert len(ids) == len(set(ids)) == 8
            latest = [next(row["outcome"] for row in rows if row["operation_id"] == key) for key in reversed(ids)]
            assert latest == ["confirmed_presence", "accepted_pending", "rejected", "timeout",
                              "unknown", "accepted_pending", "duplicate", "invalid"], latest
            print("Recreated container, day +3:", latest)
    finally:
        server.should_exit = True
        worker.join(timeout=5)
        assert not worker.is_alive()
for path in root.glob("*.jsonl"):
    assert path.stat().st_size <= 1024
    assert "SECRET" not in path.read_text()
