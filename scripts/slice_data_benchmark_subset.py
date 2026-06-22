#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a positional slice of a normalized data-analysis tasks.jsonl.")
    parser.add_argument("--input", required=True, help="Input tasks.jsonl manifest.")
    parser.add_argument("--output-dir", required=True, help="Directory where sliced tasks.jsonl will be written.")
    parser.add_argument("--start-index", type=int, default=1, help="1-based inclusive start index.")
    parser.add_argument("--max-examples", type=int, required=True, help="Number of examples to keep.")
    parser.add_argument("--source-suffix", default="tail_slice", help="Suffix added to source metadata.")
    args = parser.parse_args()

    input_path = Path(args.input).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = _read_rows(input_path)
    start = max(0, args.start_index - 1)
    selected = rows[start : start + args.max_examples]
    normalized = [_normalize_paths(row, input_path.parent, args.source_suffix) for row in selected]

    output_manifest = output_dir / "tasks.jsonl"
    with output_manifest.open("w", encoding="utf-8") as f:
        for row in normalized:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    (output_dir / "README.md").write_text(
        "\n".join(
            [
                "# Sliced DataBench/Data-Analysis Subset",
                "",
                f"Input: `{input_path}`",
                f"Start index: `{args.start_index}`",
                f"Task count: `{len(normalized)}`",
                "",
                "This slice is intended for validation after development-set analysis.",
                "Targets remain post-hoc scoring fields and must not be used by runtime logic.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(f"Wrote {len(normalized)} tasks to {output_manifest}")
    return 0


def _read_rows(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _normalize_paths(row: dict[str, Any], input_root: Path, source_suffix: str) -> dict[str, Any]:
    out = dict(row)
    files = out.get("data_files") or []
    normalized_files = []
    for item in files:
        path = Path(str(item)).expanduser()
        if not path.is_absolute():
            path = (input_root / path).resolve()
        normalized_files.append(str(path))
    out["data_files"] = normalized_files
    out["source"] = f"{out.get('source', 'data_analysis')}:{source_suffix}"
    metadata = dict(out.get("metadata") or {})
    metadata["slice_source_manifest"] = str(input_root / "tasks.jsonl")
    out["metadata"] = metadata
    return out


if __name__ == "__main__":
    raise SystemExit(main())
