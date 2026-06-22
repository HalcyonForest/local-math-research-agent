from __future__ import annotations

import json

from langgraph_math_research_agent.data_analysis.canary import (
    classify_canary_status,
    detect_canary_cases,
    run_canary_replay,
    summarize_canary_rows,
)


def _prediction(**overrides):
    row = {
        "problem_id": "p1",
        "question": "Is the top city not outside the United States?",
        "expected_answer_type": "boolean",
        "final_answer": "New York",
        "target_answer": "True",
        "is_correct": False,
        "evidence_selection_basis": "answer_type_mismatch",
        "semantic_risk_flags": [],
        "portfolio_selection": {},
        "compiler_answer": None,
        "simple_alternate_answer": None,
        "simple_alternate_execution_passed": False,
        "code_execution_status": "passed",
    }
    row.update(overrides)
    return row


def test_canary_status_classification():
    assert classify_canary_status(baseline_correct=False, variant_correct=True) == "fixed"
    assert classify_canary_status(baseline_correct=True, variant_correct=False) == "regressed"
    assert classify_canary_status(baseline_correct=True, variant_correct=True) == "unchanged_correct"
    assert classify_canary_status(baseline_correct=False, variant_correct=False) == "unchanged_wrong"
    assert classify_canary_status(baseline_correct=False, variant_correct=False, applicable=False) == "not_applicable"


def test_canary_detects_historical_failure_patterns():
    baseline = _prediction(answer_type_mismatch=True)
    variant = _prediction(
        final_answer="True",
        is_correct=True,
        evidence_selection_basis="failed_only_simple_repair",
        compiler_answer="False",
        simple_alternate_answer="True",
        simple_alternate_execution_passed=True,
        code_execution_status="failed",
        semantic_risk_flags=["case_sensitive_categorical_match", "unsupported_extra_filter"],
    )

    cases = detect_canary_cases(baseline, variant)

    assert "boolean_answer_type_mismatch" in cases
    assert "negated_boolean" in cases
    assert "case_sensitive_category" in cases
    assert "compiler_vs_simple_disagreement" in cases
    assert "failed_runtime_valid_simple" in cases
    assert "unsupported_extra_filter" in cases


def test_canary_replay_writes_json_and_markdown_report(tmp_path):
    baseline = [_prediction()]
    variant = [_prediction(final_answer="True", is_correct=True, evidence_selection_basis="failed_only_simple_repair")]

    report = run_canary_replay(baseline, variant, output_dir=tmp_path)

    assert report["summary"]["fixed_count"] >= 1
    assert report["summary"]["regressed_count"] == 0
    assert (tmp_path / "canary_report.json").exists()
    assert (tmp_path / "canary_report.md").exists()
    saved = json.loads((tmp_path / "canary_report.json").read_text(encoding="utf-8"))
    assert saved["summary"]["note"].startswith("Canary replay")


def test_canary_summary_counts_pass_rate_without_not_applicable():
    summary = summarize_canary_rows(
        [
            {"status": "fixed"},
            {"status": "unchanged_correct"},
            {"status": "regressed"},
            {"status": "not_applicable"},
        ]
    )

    assert summary["canary_pass_rate"] == 2 / 3
    assert summary["fixed_count"] == 1
    assert summary["regressed_count"] == 1
