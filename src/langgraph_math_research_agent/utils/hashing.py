from __future__ import annotations

import hashlib
import json

from .text import normalize_text


def stable_hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def normalized_hash(text: str) -> str:
    return stable_hash(normalize_text(text).lower())
