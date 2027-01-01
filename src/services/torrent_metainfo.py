"""Validate bounded torrent metadata and identify it from the original info bytes."""

import hashlib
import re


class BencodeReader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0
        self.info = b""
        self.values_left = 250_000

    def number(self, marker, pattern):
        end = self.data.find(marker, self.pos, self.pos + 22)
        if end == -1 or not re.fullmatch(pattern, self.data[self.pos:end]):
            raise ValueError("Invalid bencode number")
        value = int(self.data[self.pos:end])
        self.pos = end + 1
        return value

    def read(self, depth=0):
        self.values_left -= 1
        if depth > 64 or self.values_left < 0 or self.pos >= len(self.data):
            raise ValueError("Invalid bencode structure")
        tag = self.data[self.pos:self.pos + 1]
        if tag == b"i":
            self.pos += 1
            return self.number(b"e", rb"0|-?[1-9][0-9]*")
        if tag in (b"l", b"d"):
            self.pos += 1
            value = [] if tag == b"l" else {}
            while self.data[self.pos:self.pos + 1] != b"e":
                if tag == b"l":
                    value.append(self.read(depth + 1))
                    continue
                key = self.read(depth + 1)
                if not isinstance(key, bytes) or key in value:
                    raise ValueError("Invalid bencode key")
                start = self.pos
                value[key] = self.read(depth + 1)
                if depth == 0 and key == b"info":
                    self.info = self.data[start:self.pos]
            self.pos += 1
            return value
        length = self.number(b":", rb"0|[1-9][0-9]*")
        end = self.pos + length
        if end > len(self.data):
            raise ValueError("Incomplete bencode string")
        value = self.data[self.pos:end]
        self.pos = end
        return value


def valid_length(value):
    return type(value) is int and value >= 0


def v1_length(info):
    if b"files" not in info:
        return info.get(b"length")
    files = info[b"files"]
    if b"length" in info or not isinstance(files, list) or not files:
        return None
    size = 0
    for file in files:
        if not isinstance(file, dict) or not valid_length(file.get(b"length")):
            return None
        path = file.get(b"path")
        if not isinstance(path, list) or not path or not all(isinstance(p, bytes) and p for p in path):
            return None
        size += file[b"length"]
    return size


def valid_file_tree(tree):
    if not isinstance(tree, dict) or not tree:
        return False
    if b"" in tree:
        item = tree[b""]
        return len(tree) == 1 and isinstance(item, dict) and valid_length(item.get(b"length"))
    return all(valid_file_tree(child) for child in tree.values())


def torrent_file_hashes(data: bytes) -> list[str]:
    reader = BencodeReader(data)
    root = reader.read()
    info = root.get(b"info") if isinstance(root, dict) else None
    if reader.pos != len(data) or not isinstance(info, dict):
        raise ValueError("Missing torrent info dictionary")
    name = info.get(b"name")
    piece_length = info.get(b"piece length")
    if not isinstance(name, bytes) or not name or not valid_length(piece_length) or not piece_length:
        raise ValueError("Invalid torrent name or piece length")
    version = info.get(b"meta version")
    hashes = []
    if version is None or b"pieces" in info:
        pieces = info.get(b"pieces")
        size = v1_length(info)
        if not valid_length(size) or not isinstance(pieces, bytes):
            raise ValueError("Invalid v1 torrent metadata")
        if len(pieces) != 20 * ((size + piece_length - 1) // piece_length):
            raise ValueError("Invalid torrent piece count")
        hashes.append(hashlib.sha1(reader.info).hexdigest())
    if version is not None:
        tree = info.get(b"file tree")
        if version != 2 or piece_length < 16384 or piece_length & (piece_length - 1):
            raise ValueError("Unsupported torrent metadata version or piece length")
        if not valid_file_tree(tree) or b"" in tree:
            raise ValueError("Invalid v2 torrent file tree")
        hashes.append(hashlib.sha256(reader.info).hexdigest())
    return hashes
