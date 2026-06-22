from __future__ import annotations

import json

from langgraph_math_research_agent.data_analysis.step_validator import extract_step_outputs, validate_step_outputs


def _stdout(step_outputs: dict, answer: str = "2") -> str:
    return f"STEP_OUTPUTS_JSON: {json.dumps(step_outputs)}\nFinal answer: {answer}\n"


def _probe() -> dict:
    return {
        "resolved_columns": [
            {"column": "city"},
            {"column": "spend"},
            {"column": "is_active"},
        ],
        "resolved_values": [{"value": "Brooklyn", "column": "city"}],
        "candidate_filters": [{"column": "city", "value": "Brooklyn", "matched_row_count": 2}],
        "warnings": [],
    }


def _plan(required_operations: list[str]) -> dict:
    return {
        "required_operations": required_operations,
        "steps": [],
    }


def test_extract_step_outputs_json():
    payload = {"grounded_columns": ["city"], "final_answer": "Brooklyn"}

    assert extract_step_outputs(_stdout(payload, answer="Brooklyn")) == payload


def test_validator_fails_unique_question_without_unique_operation():
    report = validate_step_outputs(
        "How many unique city values are there?",
        _plan(["nunique", "drop_duplicates"]),
        _probe(),
        "import pandas as pd\nanswer = len(df['city'])",
        {"status": "passed", "answer": "3", "stdout": _stdout({"grounded_columns": ["city"], "operation_used": "len", "filter_row_count": 3})},
    )

    assert not report.step_validation_passed
    assert "aggregate_or_rank" in report.failed_steps
    assert any(warning["type"] == "unique_without_nunique_or_drop_duplicates" for warning in report.warnings)


def test_validator_fails_missingness_without_null_check():
    report = validate_step_outputs(
        "How many missing spend values are there?",
        _plan(["isna"]),
        _probe(),
        "answer = len(df['spend'])",
        {"status": "passed", "answer": "0", "stdout": _stdout({"grounded_columns": ["spend"], "operation_used": "len", "filter_row_count": 3})},
    )

    assert not report.step_validation_passed
    assert any(warning["type"] == "missingness_without_null_check" for warning in report.warnings)


def test_validator_fails_mean_with_fillna_zero():
    report = validate_step_outputs(
        "What is the average spend?",
        _plan(["mean"]),
        _probe(),
        "answer = df['spend'].fillna(0).mean()",
        {"status": "passed", "answer": "20", "stdout": _stdout({"grounded_columns": ["spend"], "operation_used": "mean", "filter_row_count": 3})},
    )

    assert not report.step_validation_passed
    assert any(warning["type"] == "mean_fillna_zero" for warning in report.warnings)


def test_validator_fails_boolean_non_boolean_answer():
    report = validate_step_outputs(
        "Is there any active city?",
        _plan(["any"]),
        _probe(),
        "answer = df['city'].iloc[0]",
        {"status": "passed", "answer": "Brooklyn", "stdout": _stdout({"grounded_columns": ["city"], "operation_used": "any", "filter_row_count": 1}, answer="Brooklyn")},
    )

    assert not report.step_validation_passed
    assert any(warning["type"] == "boolean_non_boolean_final_answer" for warning in report.warnings)


def test_validator_flags_zero_row_filter_when_probe_expected_matches():
    report = validate_step_outputs(
        "How many rows are for Brooklyn?",
        _plan(["len"]),
        _probe(),
        "answer = len(df[df['city'] == 'brooklyn'])",
        {"status": "passed", "answer": "0", "stdout": _stdout({"grounded_columns": ["city"], "grounded_values": ["Brooklyn"], "operation_used": "len", "filter_row_count": 0})},
    )

    assert not report.step_validation_passed
    assert any(warning["type"] == "zero_row_filter" for warning in report.warnings)


def test_validator_passes_clean_scalar_aggregate():
    report = validate_step_outputs(
        "What is the average spend?",
        _plan(["mean"]),
        _probe(),
        "answer = df['spend'].mean()",
        {"status": "passed", "answer": "20", "stdout": _stdout({"grounded_columns": ["spend"], "operation_used": "mean", "filter_row_count": 3})},
    )

    assert report.step_validation_passed
    assert report.required_operation_passed

