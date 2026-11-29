import base64
import re
from urllib.parse import parse_qs, urlsplit


def torrent_link_hash(link: str) -> str | None:
    """Return a magnet's info hash, or None for an HTTP(S) torrent URL."""
    if not link or any(c.isspace() or ord(c) < 32 for c in link):
        raise ValueError("Invalid torrent link")

    url = urlsplit(link)
    if url.scheme in {"http", "https"} and url.hostname:
        _ = url.port
        return None
    if url.scheme == "magnet":
        for topic in parse_qs(url.query).get("xt", []):
            kind, _, digest = topic.lower().rpartition(":")
            if kind == "urn:btih":
                if re.fullmatch("[a-f0-9]{40}", digest):
                    return digest
                if re.fullmatch("[a-z2-7]{32}", digest):
                    return base64.b32decode(digest.upper()).hex()
            if kind == "urn:btmh" and re.fullmatch("1220[a-f0-9]{64}", digest):
                return digest[4:]
    raise ValueError("Invalid torrent link")
