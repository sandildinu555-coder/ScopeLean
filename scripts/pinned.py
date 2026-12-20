"""Read only the known Lean files. Never evaluate contents or invoke Git."""
import hashlib
import json
from pathlib import Path

from scripts.datasets import DATA

HASHES = json.loads((DATA / "reference/sha256.json").read_text(encoding="utf-8"))


def pinned(path: Path) -> tuple[str, str]:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    digest = hashlib.sha256(raw).hexdigest()
    if HASHES.get(path.name) != digest:
        raise ValueError(f"Unexpected revision or modified file: {path.name}")
    return raw.decode("utf-8"), digest
