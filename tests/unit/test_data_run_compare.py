from __future__ import annotations

import json

from langgraph_math_research_agent.data_analysis.run_compare import (
    compare_prediction_runs,
    load_predictions,
    write_comparison_report,
)


def _prediction(problem_id: str, answer: str | None, target: str, **overrides):
    row = {
        "problem_id": problem_id,
        "question": f"Question {problem_id}?",
        "final_answer": answer,
        "target_answer": target,
        "evidence_selection_basis": "executed_primary_code",
        "evidence_tier": "finite_support",
        "code_execution_passed": True,
        "independent_verification_passed": False,
        "repair_attempted": False,
        "latency_sec": 1.0,
        "semantic_risk_flags": [],
        "selected_playbook_ids": [],
        "task_type_report": {"task_types": []},
    }
    row.update(overrides)
    return row


def test_compare_prediction_runs_counts_fixes_and_regressions():
    baseline = [
        _prediction("p1", "wrong", "right"),
        _prediction("p2", "right", "right"),
        _prediction("p3", "same", "same"),
    ]
    variant = [
        _prediction("p1", "right", "right", evidence_selection_basis="independent_verification_override"),
        _prediction("p2", "wrong", "right", evidence_selection_basis="llm_or_failed_code"),
        _prediction("p3", "same", "same"),
    ]

    report = compare_prediction_runs(baseline, variant, baseline_name="base", variant_name="variant")

    assert report["summary"]["baseline_accuracy"] == 2 / 3
    assert report["summary"]["variant_accuracy"] == 2 / 3
    assert report["summary"]["fixed_count"] == 1
    assert report["summary"]["regression_count"] == 1
    assert report["summary"]["net_gain_count"] == 0
    assert {row["status"] for row in report["rows"]} == {"fixed", "regressed", "unchanged_correct"}


def test_compare_report_writes_json_csv_and_markdown(tmp_path):
    baseline = [_prediction("p1", "wrong", "right")]
    variant = [
        _prediction(
            "p1",
            "right",
            "right",
            selected_playbook_ids=["mean_denominator"],
            task_type_report={"task_types": ["mean_denominator"]},
        )
    ]
    report = compare_prediction_runs(baseline, variant)
    write_comparison_report(report, tmp_path)

    assert (tmp_path / "comparison.json").exists()
    assert (tmp_path / "comparison.csv").exists()
    assert (tmp_path / "comparison.md").exists()
    saved = json.loads((tmp_path / "comparison.json").read_text(encoding="utf-8"))
    assert saved["summary"]["fixed_count"] == 1
    assert "mean_denominator" in saved["summary"]["variant_playbook_frequency"]


def test_load_predictions_reads_jsonl(tmp_path):
    path = tmp_path / "predictions.jsonl"
    path.write_text(json.dumps(_prediction("p1", "1", "1")) + "\n", encoding="utf-8")
    assert load_predictions(path)[0]["problem_id"] == "p1"
