from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_slice_data_benchmark_subset_writes_absolute_file_paths(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("x\n1\n", encoding="utf-8")
    manifest = tmp_path / "tasks.jsonl"
    rows = [
        {"id": "a", "question": "q1", "target": "1", "data_files": ["data.csv"], "source": "unit", "metadata": {}},
        {"id": "b", "question": "q2", "target": "1", "data_files": ["data.csv"], "source": "unit", "metadata": {}},
    ]
    manifest.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    output_dir = tmp_path / "slice"

    subprocess.run(
        [
            sys.executable,
            "scripts/slice_data_benchmark_subset.py",
            "--input",
            str(manifest),
            "--output-dir",
            str(output_dir),
            "--start-index",
            "2",
            "--max-examples",
            "1",
        ],
        check=True,
    )

    output_rows = [json.loads(line) for line in (output_dir / "tasks.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(output_rows) == 1
    assert output_rows[0]["id"] == "b"
    assert Path(output_rows[0]["data_files"][0]).is_absolute()
    assert output_rows[0]["metadata"]["slice_source_manifest"].endswith("tasks.jsonl")
