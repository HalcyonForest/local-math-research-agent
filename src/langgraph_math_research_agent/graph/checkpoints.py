from __future__ import annotations

import json
from pathlib import Path

from .state import ResearchState


def save_checkpoint(state: ResearchState, path: str | Path) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state, indent=2, sort_keys=True, default=str), encoding="utf-8")


def load_checkpoint(path: str | Path) -> ResearchState:
    return ResearchState(**json.loads(Path(path).read_text(encoding="utf-8")))
