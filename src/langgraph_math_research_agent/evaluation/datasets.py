from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class MathExample:
    id: str
    problem: str
    target: str | None = None
    subject: str | None = None
    difficulty: str | None = None
    source: str | None = None


def load_jsonl_dataset(path: str | Path, max_examples: int | None = None) -> list[MathExample]:
    examples: list[MathExample] = []
    with Path(path).open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            examples.append(MathExample(id=str(row["id"]), problem=row["problem"], target=row.get("target"), subject=row.get("subject"), difficulty=row.get("difficulty"), source=row.get("source")))
            if max_examples and len(examples) >= max_examples:
                break
    return examples


def split_size(split: str, fallback: int) -> int:
    for token in split.split("_"):
        if token.isdigit():
            return int(token)
    return fallback
