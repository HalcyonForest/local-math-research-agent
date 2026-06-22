from __future__ import annotations

from langgraph_math_research_agent.data_analysis.semantic_checks import build_semantic_risk_report


def test_detects_boolean_intermediate_answer():
    report = build_semantic_risk_report(
        question="Is the city with the most billionaires in the United States?",
        expected_answer_type="boolean",
        primary_code="print('Final answer:', 'New York')",
        primary_result={"status": "passed", "answer": "New York"},
        evidence_basis="answer_type_mismatch",
    )
    assert "answer_type_mismatch" in report.flags
    assert "boolean_intermediate_answer" in report.flags
    assert report.severity == "critical"


def test_detects_case_sensitive_categorical_match():
    artifacts = [
        {
            "artifact_type": "ColumnStatsArtifact",
            "stats": {"borough": {"type": "categorical", "examples": ["BROOKLYN", "QUEENS"]}},
        }
    ]
    report = build_semantic_risk_report(
        question="Are there any complaints in Brooklyn?",
        expected_answer_type="boolean",
        primary_code='print(df[df["borough"] == "Brooklyn"].shape[0] > 0)',
        primary_result={"status": "passed", "answer": "False"},
        data_artifacts=artifacts,
    )
    assert "case_sensitive_categorical_match" in report.flags


def test_detects_midnight_24_convention():
    report = build_semantic_risk_report(
        question="How many trips happened at midnight?",
        expected_answer_type="number",
        primary_code='df[df["hour"] == 24]',
        primary_result={"status": "passed", "answer": "0"},
    )
    assert "midnight_24_convention" in report.flags


def test_detects_mean_fillna_zero_and_rounded_mean():
    report = build_semantic_risk_report(
        question="What is the average gross annual salary?",
        expected_answer_type="number",
        primary_code='answer = round(df["salary"].fillna(0).mean())',
        primary_result={"status": "passed", "answer": "56182"},
    )
    assert "mean_fillna_zero" in report.flags
    assert "rounded_mean" in report.flags


def test_detects_label_sort_after_value_counts():
    report = build_semantic_risk_report(
        question="Which body complexity has the least number of respondents?",
        expected_answer_type="category",
        primary_code='answer = df["body"].value_counts().sort_index().idxmin()',
        primary_result={"status": "passed", "answer": "Technical Education"},
    )
    assert "label_sort_after_value_counts" in report.flags


def test_detects_negated_boolean_statement():
    report = build_semantic_risk_report(
        question="No tornado has a length greater than 100 miles.",
        expected_answer_type="boolean",
        primary_code="print('Final answer:', False)",
        primary_result={"status": "passed", "answer": "False"},
    )
    assert "negated_boolean_statement" in report.flags
    assert report.critical is True


def test_polarity_sensitive_flag_is_opt_in_and_noncritical():
    base = build_semantic_risk_report(
        question="Are all records greater than 10?",
        expected_answer_type="boolean",
        primary_code="print('Final answer:', True)",
        primary_result={"status": "passed", "answer": "True"},
    )
    assert "polarity_sensitive_question" not in base.flags

    report = build_semantic_risk_report(
        question="Are all records greater than 10?",
        expected_answer_type="boolean",
        primary_code="print('Final answer:', True)",
        primary_result={"status": "passed", "answer": "True"},
        enable_polarity_flag=True,
    )
    assert "polarity_sensitive_question" in report.flags
    assert report.critical is False


def test_mean_denominator_guard_detects_unrequested_filter_only_when_enabled():
    base = build_semantic_risk_report(
        question="What is the average salary?",
        expected_answer_type="number",
        primary_code='answer = df[df["department"] == "Sales"]["salary"].mean()',
        primary_result={"status": "passed", "answer": "10"},
    )
    assert "mean_extra_filter_without_question_filter" not in base.flags

    report = build_semantic_risk_report(
        question="What is the average salary?",
        expected_answer_type="number",
        primary_code='answer = df[df["department"] == "Sales"]["salary"].mean()',
        primary_result={"status": "passed", "answer": "10"},
        enable_mean_denominator_guard=True,
    )
    assert "mean_extra_filter_without_question_filter" in report.flags
    assert report.critical is True
