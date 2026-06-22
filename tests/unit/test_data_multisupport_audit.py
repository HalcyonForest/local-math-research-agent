from __future__ import annotations

from langgraph_math_research_agent.data_analysis.multisupport_audit import (
    build_multisupport_audit_report,
    should_trigger_multisupport_repair,
)


def _audit(**overrides):
    kwargs = {
        "question": "What is the total revenue?",
        "expected_answer_type": "number",
        "primary_code": "print('Final answer:', 840)",
        "verification_code": "print('Final answer:', 840)",
        "final_answer": "840",
        "semantic_risk_report": {},
        "compiler_selection": {},
        "beam_selection": {"selection_basis": "primary_and_independent_verification_agree"},
        "data_artifacts": [],
    }
    kwargs.update(overrides)
    return build_multisupport_audit_report(**kwargs)


def test_detects_shared_code_shape_agreement_as_low_risk_only():
    code = "print('Final answer:', df['city'].value_counts().idxmax())"
    report = _audit(
        question="What is the most common city?",
        expected_answer_type="category",
        primary_code=code,
        verification_code=code,
        final_answer="Paris",
    )

    assert "same_code_shape_agreement" in report.flags
    assert report.risk_level == "low"
    assert report.demote_multi_support is False
    assert should_trigger_multisupport_repair(report) is False


def test_detects_zero_row_filter_agreement():
    code = "print('Final answer:', int((df['borough'] == 'Brooklyn').sum()))"
    report = _audit(
        question="How many rows are in Brooklyn?",
        primary_code=code,
        verification_code=code,
        final_answer="0",
    )

    assert "zero_row_filter_agreement" in report.flags
    assert report.risk_level == "high"
    assert report.demote_multi_support is True


def test_detects_missingness_without_missingness_operation():
    report = _audit(
        question="How many rows have missing age?",
        primary_code="print('Final answer:', len(df[df['age'] == 'missing']))",
        verification_code="print('Final answer:', len(df[df['age'] == 'missing']))",
        final_answer="0",
    )

    assert "suspicious_missingness_count" in report.flags
    assert "zero_row_filter_agreement" in report.flags
    assert report.risk_level == "critical"
    assert should_trigger_multisupport_repair(report) is True


def test_detects_unique_question_without_unique_operation():
    report = _audit(
        question="How many unique countries are represented?",
        primary_code="print('Final answer:', len(df['country']))",
        verification_code="print('Final answer:', df['country'].shape[0])",
        final_answer="100",
    )

    assert "unique_wrong_level_risk" in report.flags
    assert report.demote_multi_support is True


def test_detects_rank_question_without_rank_operation():
    report = _audit(
        question="Which region has the most customers?",
        expected_answer_type="category",
        primary_code="print('Final answer:', df['region'].iloc[0])",
        verification_code="print('Final answer:', df['region'].iloc[0])",
        final_answer="EU",
    )

    assert "rank_granularity_risk" in report.flags
    assert report.risk_level == "high"


def test_detects_boolean_polarity_without_explicit_condition():
    report = _audit(
        question="Are all players greater than 90 overall?",
        expected_answer_type="boolean",
        primary_code="print('Final answer:', True)",
        verification_code="print('Final answer:', True)",
        final_answer="True",
    )

    assert "boolean_polarity_risk" in report.flags
    assert report.demote_multi_support is True


def test_detects_aggregate_zero_or_extreme_risk():
    report = _audit(
        question="What is the total revenue?",
        primary_code="print('Final answer:', df['revenue'].sum())",
        verification_code="print('Final answer:', df['revenue'].sum())",
        final_answer="0",
    )

    assert "aggregate_zero_or_extreme_risk" in report.flags
    assert report.risk_level == "high"


def test_null_answer_risk_is_disabled_by_default():
    code = "print('Final answer:', df['gender'].value_counts().idxmax() if False else None)"
    report = _audit(
        question="What's the most common gender among survivors?",
        expected_answer_type="category",
        primary_code=code,
        verification_code=code,
        final_answer="None",
    )

    assert "null_answer_multisupport_risk" not in report.flags
    assert report.risk_level == "low"


def test_detects_null_answer_risk_when_enabled_for_category_rank_question():
    code = "print('Final answer:', df['gender'].value_counts().idxmax() if False else None)"
    report = _audit(
        question="What's the most common gender among survivors?",
        expected_answer_type="category",
        primary_code=code,
        verification_code=code,
        final_answer="None",
        enable_null_answer_risk=True,
    )

    assert "null_answer_multisupport_risk" in report.flags
    assert report.risk_level == "critical"
    assert report.demote_multi_support is True
    assert should_trigger_multisupport_repair(report) is True


def test_null_answer_risk_skips_boolean_questions():
    report = _audit(
        question="Is there any passenger among survivors?",
        expected_answer_type="boolean",
        primary_code="print('Final answer:', None)",
        verification_code="print('Final answer:', None)",
        final_answer="None",
        enable_null_answer_risk=True,
    )

    assert "null_answer_multisupport_risk" not in report.flags


def test_detects_question_value_not_grounded_from_artifacts():
    artifacts = [
        {
            "artifact_type": "ColumnStatsArtifact",
            "stats": {"borough": {"type": "categorical", "examples": ["BROOKLYN", "QUEENS"]}},
        }
    ]
    report = _audit(
        question="How many rows are in Brooklyn?",
        primary_code="print('Final answer:', len(df))",
        verification_code="print('Final answer:', len(df))",
        final_answer="10",
        data_artifacts=artifacts,
    )

    assert "question_value_not_grounded" in report.flags
    assert report.risk_level == "low"


def test_clean_multisupport_remains_unchanged():
    report = _audit(
        question="What is the average revenue?",
        primary_code="print('Final answer:', df['revenue'].mean())",
        verification_code="print('Final answer:', df['revenue'].mean())",
        final_answer="140.0",
    )

    assert report.risk_level == "low"
    assert report.demote_multi_support is False
    assert should_trigger_multisupport_repair(report) is False
