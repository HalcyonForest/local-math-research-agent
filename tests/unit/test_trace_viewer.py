from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_trace_viewer_renders_prediction_fields(tmp_path: Path) -> None:
    predictions = tmp_path / "predictions.jsonl"
    predictions.write_text(
        json.dumps(
            {
                "problem_id": "task_1",
                "question": "What is the most common category?",
                "final_answer": "female",
                "target_answer": "female",
                "is_correct": True,
                "evidence_selection_basis": "multisupport_audit_simple_repair",
                "evidence_tier": "finite_support",
                "semantic_risk_flags": ["null_answer_multisupport_risk"],
                "portfolio_selected_source": "multisupport_audit",
                "code_execution_status": "passed",
                "latency_sec": 12.3,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    output = tmp_path / "viewer.html"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/render_data_trace_viewer.py",
            "--predictions",
            str(predictions),
            "--output",
            str(output),
            "--max-rows",
            "10",
        ],
        cwd=Path(__file__).resolve().parents[2],
        text=True,
        capture_output=True,
        check=True,
    )

    assert "wrote" in result.stdout
    html = output.read_text(encoding="utf-8")
    assert "Data Trace Viewer" in html
    assert "task_1" in html
    assert "What is the most common category?" in html
    assert "female" in html
    assert "multisupport_audit_simple_repair" in html
    assert "null_answer_multisupport_risk" in html


def test_trace_viewer_handles_missing_optional_fields(tmp_path: Path) -> None:
    predictions = tmp_path / "predictions.jsonl"
    predictions.write_text('{"problem_id": "task_2", "question": "Q?", "final_answer": "42"}\n', encoding="utf-8")
    output = tmp_path / "viewer.html"

    subprocess.run(
        [
            sys.executable,
            "scripts/render_data_trace_viewer.py",
            "--predictions",
            str(predictions),
            "--output",
            str(output),
        ],
        cwd=Path(__file__).resolve().parents[2],
        text=True,
        capture_output=True,
        check=True,
    )

    html = output.read_text(encoding="utf-8")
    assert "task_2" in html
    assert "wrong" in html
