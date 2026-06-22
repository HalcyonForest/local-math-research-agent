#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any


QUESTION_KEYS = ["question", "instruction", "problem", "query"]
TARGET_KEYS = ["target", "answer", "gold", "expected_answer", "expected"]
FILE_KEYS = ["data_files", "files", "csv_files", "data_file"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Normalize a local CSV/data-analysis benchmark subset into tasks.jsonl.")
    parser.add_argument("--input", required=True, help="Input JSONL manifest or directory containing tasks/manifest JSONL.")
    parser.add_argument("--output-dir", required=True, help="Output subset directory.")
    parser.add_argument("--source", default="local_data_analysis_subset")
    parser.add_argument("--max-examples", type=int)
    parser.add_argument("--copy-files", action="store_true", help="Copy referenced CSV files into output-dir/csv.")
    args = parser.parse_args()

    input_manifest = _resolve_manifest(Path(args.input).expanduser())
    output_dir = Path(args.output_dir).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)
    copied_dir = output_dir / "csv"
    if args.copy_files:
        copied_dir.mkdir(exist_ok=True)

    rows = []
    missing: list[str] = []
    with input_manifest.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            raw = json.loads(line)
            if args.max_examples and len(rows) >= args.max_examples:
                break
            normalized, row_missing = _normalize_row(raw, input_manifest.parent, output_dir, copied_dir if args.copy_files else None, args.source)
            missing.extend(row_missing)
            rows.append(normalized)

    if missing:
        raise FileNotFoundError("Missing referenced data files:\n" + "\n".join(sorted(set(missing))))

    manifest = output_dir / "tasks.jsonl"
    with manifest.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    readme = output_dir / "README.md"
    if not readme.exists():
        readme.write_text(
            "\n".join(
                [
                    "# Local Data-Analysis Benchmark Subset",
                    "",
                    f"Source label: `{args.source}`",
                    f"Input manifest: `{input_manifest}`",
                    f"Task count: `{len(rows)}`",
                    "",
                    "This subset is normalized for the local research-agent data-analysis runtime.",
                    "Targets are used only for post-hoc scoring and must not be inserted into prompts.",
                    "",
                ]
            ),
            encoding="utf-8",
        )

    print(f"Wrote {len(rows)} tasks to {manifest}")
    if args.copy_files:
        print(f"Copied CSV files to {copied_dir}")
    return 0


def _resolve_manifest(path: Path) -> Path:
    if path.is_file():
        return path.resolve()
    for name in ("tasks.jsonl", "manifest.jsonl", "data_analysis.jsonl"):
        candidate = path / name
        if candidate.exists():
            return candidate.resolve()
    raise FileNotFoundError(f"Could not find JSONL manifest under {path}")


def _normalize_row(raw: dict[str, Any], input_root: Path, output_dir: Path, copied_dir: Path | None, source: str) -> tuple[dict[str, Any], list[str]]:
    question = _first(raw, QUESTION_KEYS)
    target = _first(raw, TARGET_KEYS)
    files = _first(raw, FILE_KEYS) or []
    if isinstance(files, str):
        files = [files]
    if not question:
        raise ValueError(f"Row {raw.get('id')} is missing a question/instruction field")
    normalized_files: list[str] = []
    missing: list[str] = []
    for item in files:
        src = Path(str(item)).expanduser()
        if not src.is_absolute():
            src = (input_root / src).resolve()
        if not src.exists():
            missing.append(str(src))
            continue
        if copied_dir is not None:
            destination = _unique_destination(copied_dir, src.name)
            shutil.copy2(src, destination)
            normalized_files.append(str(destination.relative_to(output_dir)))
        else:
            normalized_files.append(str(src))
    metadata = {
        key: value
        for key, value in raw.items()
        if key not in {"id", *QUESTION_KEYS, *TARGET_KEYS, *FILE_KEYS, "source"}
    }
    return (
        {
            "id": str(raw.get("id") or f"data_{abs(hash(str(question))) % 10_000_000}"),
            "question": str(question),
            "target": None if target is None else str(target),
            "data_files": normalized_files,
            "source": str(raw.get("source") or source),
            "metadata": metadata,
        },
        missing,
    )


def _first(row: dict[str, Any], keys: list[str]) -> Any:
    for key in keys:
        if key in row:
            return row[key]
    return None


def _unique_destination(directory: Path, name: str) -> Path:
    candidate = directory / name
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    i = 2
    while True:
        next_candidate = directory / f"{stem}_{i}{suffix}"
        if not next_candidate.exists():
            return next_candidate
        i += 1


if __name__ == "__main__":
    raise SystemExit(main())
