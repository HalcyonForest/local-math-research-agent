from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DataAnalysisExample:
    id: str
    question: str
    target: str | None
    data_files: list[Path]
    source: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


def load_data_analysis_dataset(path: str | Path, max_examples: int | None = None) -> list[DataAnalysisExample]:
    """Load a lightweight DAEval-style manifest.

    Supported input:
    - JSONL file with id/question/target/data_files.
    - directory containing tasks.jsonl or manifest.jsonl.

    Data file paths are resolved relative to the manifest directory.
    """
    requested = Path(path).expanduser()
    manifest = _resolve_manifest(requested)
    root = manifest.parent
    examples: list[DataAnalysisExample] = []
    with manifest.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            question = row.get("question") or row.get("instruction") or row.get("problem") or row.get("query")
            if not question:
                raise ValueError(f"data-analysis row {row.get('id')} missing question/instruction")
            files = row.get("data_files") or row.get("files") or row.get("csv_files") or row.get("data_file") or []
            if isinstance(files, str):
                files = [files]
            data_files = [(root / str(file)).resolve() if not Path(str(file)).expanduser().is_absolute() else Path(str(file)).expanduser().resolve() for file in files]
            missing = [str(file) for file in data_files if not file.exists()]
            if missing:
                raise FileNotFoundError(f"data-analysis row {row.get('id')} references missing files: {missing}")
            target = _first_present(row, ["target", "answer", "gold", "expected_answer", "expected"])
            metadata = _metadata_from_row(row)
            examples.append(
                DataAnalysisExample(
                    id=str(row.get("id") or f"data-{len(examples) + 1}"),
                    question=str(question),
                    target=None if target is None else str(target),
                    data_files=data_files,
                    source=row.get("source"),
                    metadata=metadata,
                )
            )
            if max_examples and len(examples) >= max_examples:
                break
    return examples


def _resolve_manifest(path: Path) -> Path:
    if path.is_file():
        return path.resolve()
    for name in ("tasks.jsonl", "manifest.jsonl", "data_analysis.jsonl"):
        candidate = path / name
        if candidate.exists():
            return candidate.resolve()
    raise FileNotFoundError(f"could not find data-analysis manifest at {path}")


def _first_present(row: dict[str, Any], keys: list[str]) -> Any:
    for key in keys:
        if key in row:
            return row[key]
    return None


def _metadata_from_row(row: dict[str, Any]) -> dict[str, Any]:
    reserved = {
        "id",
        "question",
        "instruction",
        "problem",
        "query",
        "target",
        "answer",
        "gold",
        "expected_answer",
        "expected",
        "data_files",
        "files",
        "csv_files",
        "data_file",
        "source",
        "metadata",
    }
    metadata = row.get("metadata")
    flattened = dict(metadata) if isinstance(metadata, dict) else {}
    for key, value in row.items():
        if key not in reserved:
            flattened[key] = value
    if isinstance(metadata, dict):
        flattened["raw_metadata"] = dict(metadata)
    return flattened
