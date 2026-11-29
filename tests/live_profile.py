"""Disposable, loopback-only client for the optional live walkthrough."""
import base64
import hashlib
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
from contextlib import contextmanager

import qbittorrentapi


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def until(probe, timeout=20):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = probe()
        if result:
            return result
        time.sleep(0.15)
    raise AssertionError("Timed out waiting for " + probe.__name__)


def bencode(value):
    if isinstance(value, int):
        return b"i%de" % value
    if isinstance(value, list):
        return b"l" + b"".join(map(bencode, value)) + b"e"
    if isinstance(value, dict):
        return b"d" + b"".join(bencode(k) + bencode(value[k]) for k in sorted(value)) + b"e"
    return str(len(value)).encode() + b":" + value


def fixture(name, root, blocks=8):
    data = b"isolated test data\n" * 1024
    target = root / name / "disc" / "sample.txt"
    target.parent.mkdir(parents=True)
    with target.open("wb") as stream:
        for _ in range(blocks):
            stream.write(data)
    payload = data * blocks
    piece = 256 * 1024
    info = {b"name": name.encode(), b"private": 1, b"piece length": piece,
            b"pieces": b"".join(hashlib.sha1(payload[i:i + piece]).digest()
                                 for i in range(0, len(payload), piece)),
            b"files": [{b"length": len(payload), b"path": [b"disc", b"sample.txt"]}]}
    return bencode({b"info": info}), hashlib.sha1(bencode(info)).hexdigest()


@contextmanager
def disposable_client(executable):
    with tempfile.TemporaryDirectory(prefix="twm-live-") as directory:
        root = Path(directory)
        profile = root / "profile"
        config = profile / "qBittorrent" / "config"
        config.mkdir(parents=True)
        downloads = root / "downloads"
        downloads.mkdir()
        port = free_port()
        password = secrets.token_urlsafe(24)
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha512", password.encode(), salt, 100000)
        encoded = ":".join(base64.b64encode(b).decode() for b in (salt, digest))
        (config / "qBittorrent.ini").write_text(
            "[LegalNotice]\nAccepted=true\n[Preferences]\n"
            f"WebUI\\Enabled=true\nWebUI\\Address=127.0.0.1\nWebUI\\Port={port}\n"
            f'WebUI\\Password_PBKDF2="@ByteArray({encoded})"\n'
            "General\\StartMinimized=true\nConnection\\UPnP=false\n"
            "[BitTorrent]\nSession\\InterfaceAddress=127.0.0.1\n"
            "Session\\DHTEnabled=false\nSession\\PeXEnabled=false\nSession\\LSDEnabled=false\n"
            f"Session\\DefaultSavePath={downloads.as_posix()}\n", encoding="utf-8")
        startup = None
        if os.name == "nt":
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = subprocess.SW_HIDE
        process = subprocess.Popen([executable, f"--profile={profile}", f"--webui-port={port}"],
                                   startupinfo=startup)
        client = qbittorrentapi.Client(host=f"http://127.0.0.1:{port}", username="admin",
                                       password=password, REQUESTS_ARGS={"timeout": 1},
                                       FORCE_SCHEME_FROM_HOST=True)

        def ready():
            if process.poll() is not None:
                raise RuntimeError(f"Disposable client exited with {process.returncode}")
            try:
                client.auth_log_in()
                return True
            except qbittorrentapi.APIConnectionError:
                return False

        try:
            until(ready)
            assert not client.torrents_info()
            yield root, client, port, password
        finally:
            if process.poll() is None:
                try:
                    client.app_shutdown()
                    process.wait(timeout=8)
                except (qbittorrentapi.APIError, subprocess.TimeoutExpired):
                    process.terminate()
                    process.wait(timeout=8)


if __name__ == "__main__":
    import sys
    with disposable_client(sys.argv[1]) as (root, client, port, password):
        print("qBittorrent", client.app_version(), "Web API", client.app_web_api_version())
        source, torrent_hash = fixture("Probe", root / "downloads")
        print("Add result:", client.torrents_add(torrent_files=source, is_stopped=True,
              save_path=str(root / "downloads"), content_layout="Original"))
        until(lambda: client.torrents_info(torrent_hashes=torrent_hash))
        client.torrents_recheck(torrent_hash)
        print("Files:", [f.name for f in client.torrents_files(torrent_hash)])
        until(lambda: client.torrents_info(torrent_hashes=torrent_hash) and
              client.torrents_info(torrent_hashes=torrent_hash)[0].progress == 1)
        current = client.torrents_info(torrent_hashes=torrent_hash)[0]
        print("Initial state:", current.state, "file:", client.torrents_files(torrent_hash)[0].name)
        print("Check fields:", sorted(k for k in current if "check" in k))
        print("Property fields:", sorted(k for k in client.torrents_properties(torrent_hash)
                                         if "check" in k or "piece" in k))
