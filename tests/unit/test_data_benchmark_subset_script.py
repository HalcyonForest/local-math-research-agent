from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_prepare_data_benchmark_subset_normalizes_aliases_and_copies_files(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "raw.csv").write_text("x\n1\n", encoding="utf-8")
    (source / "tasks.jsonl").write_text(
        json.dumps({"id": "row1", "query": "What is x?", "expected_answer": "1", "files": ["raw.csv"]}) + "\n",
        encoding="utf-8",
    )
    output = tmp_path / "subset"
    script = Path("scripts/prepare_data_benchmark_subset.py")
    proc = subprocess.run(
        [
            sys.executable,
            str(script),
            "--input",
            str(source),
            "--output-dir",
            str(output),
            "--source",
            "unit_test_source",
            "--copy-files",
        ],
        text=True,
        capture_output=True,
        check=True,
    )
    assert "Wrote 1 tasks" in proc.stdout
    row = json.loads((output / "tasks.jsonl").read_text(encoding="utf-8").strip())
    assert row["question"] == "What is x?"
    assert row["target"] == "1"
    assert row["source"] == "unit_test_source"
    assert row["data_files"] == ["csv/raw.csv"]
    assert (output / "csv" / "raw.csv").exists()
