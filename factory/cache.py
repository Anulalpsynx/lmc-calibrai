"""Content-addressed cache for model calls.

The key is the SHA-256 of the canonical request (stage, tier, messages, schema). The cache is
committed with the repository, so `factory run --replay` rebuilds the same task packages without
any network access or model keys.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def request_key(request: dict) -> str:
    return hashlib.sha256(canonical(request).encode()).hexdigest()


class LLMCache:
    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _path(self, key: str) -> Path:
        return self.root / key[:2] / f"{key}.json"

    def get(self, key: str) -> dict | None:
        p = self._path(key)
        if p.exists():
            return json.loads(p.read_text())
        return None

    def put(self, key: str, record: dict) -> None:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, indent=1, ensure_ascii=False))
        tmp.replace(p)
