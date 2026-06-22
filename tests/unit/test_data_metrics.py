from __future__ import annotations

from langgraph_math_research_agent.data_analysis.metrics import aggregate_data_metrics


def _prediction(**overrides):
    row = {
        "is_correct": False,
        "is_verified": False,
        "format_pass": True,
        "code_execution_status": "passed",
        "code_execution_passed": True,
        "verification_execution_status": "not_run",
        "independent_verification_passed": False,
        "evidence_supported": False,
        "evidence_selection_basis": "executed_primary_code",
        "evidence_tier": "finite_support",
        "compiler_selected": False,
        "compiler_answer": None,
        "target_answer": "1",
        "compiler_candidate_count": 0,
        "compiler_execution_success_count": 0,
        "compiler_intents": [],
        "llm_calls": 1,
        "tool_calls": 1,
        "latency_sec": 1.0,
    }
    row.update(overrides)
    return row


def test_compiler_accuracy_scores_compiler_answer_not_final_answer():
    metrics = aggregate_data_metrics(
        [
            _prediction(
                is_correct=True,
                final_answer="1",
                target_answer="1",
                compiler_selected=True,
                compiler_answer="999",
                compiler_candidate_count=1,
                compiler_execution_success_count=1,
            ),
            _prediction(
                is_correct=True,
                final_answer="1",
                target_answer="1",
                compiler_selected=True,
                compiler_answer="1",
                compiler_candidate_count=1,
                compiler_execution_success_count=1,
            ),
        ]
    )

    assert metrics["accuracy"] == 1.0
    assert metrics["compiler_supported_accuracy"] == 0.5
    assert metrics["compiler_selected_accuracy"] == 0.5


def test_failed_only_repair_metrics_count_true_fixes_and_regressions_posthoc():
    metrics = aggregate_data_metrics(
        [
            _prediction(
                is_correct=True,
                final_answer="6",
                target_answer="6",
                evidence_selection_basis="failed_only_simple_repair",
                failed_only_repair_attempted=True,
                failed_only_repair_selected=True,
                failed_only_previous_answer=None,
            ),
            _prediction(
                is_correct=False,
                final_answer="9",
                target_answer="6",
                evidence_selection_basis="failed_only_simple_repair",
                failed_only_repair_attempted=True,
                failed_only_repair_selected=True,
                failed_only_previous_answer="6",
            ),
            _prediction(
                is_correct=False,
                final_answer=None,
                target_answer="6",
                evidence_selection_basis="llm_or_failed_code",
                failed_only_repair_attempted=True,
                failed_only_repair_selected=False,
                failed_only_previous_answer=None,
            ),
        ]
    )

    assert metrics["failed_only_repair_attempt_rate"] == 1.0
    assert metrics["failed_only_repair_success_rate"] == 2 / 3
    assert metrics["failed_only_repair_selected_count"] == 2
    assert metrics["failed_only_true_fix_count"] == 1
    assert metrics["failed_only_regression_count"] == 1
    assert metrics["failed_only_override_accuracy"] == 0.5
    assert metrics["failed_only_abstain_count"] == 1


def test_consensus_metrics_count_true_fixes_and_regressions_posthoc():
    metrics = aggregate_data_metrics(
        [
            _prediction(
                is_correct=True,
                final_answer="6",
                target_answer="6",
                evidence_selection_basis="consensus_candidates_agree",
                consensus_attempted=True,
                consensus_selected=True,
                consensus_overrode=True,
                consensus_previous_answer="5",
                consensus_candidate_count=2,
                consensus_execution_success_count=2,
                consensus_valid_candidate_count=2,
                consensus_selection_basis="consensus_candidates_agree",
                consensus_trigger_reason="risky_evidence_basis:correlated_verification_agreement",
            ),
            _prediction(
                is_correct=False,
                final_answer="5",
                target_answer="6",
                evidence_selection_basis="consensus_candidates_agree",
                consensus_attempted=True,
                consensus_selected=True,
                consensus_overrode=True,
                consensus_previous_answer="6",
                consensus_candidate_count=2,
                consensus_execution_success_count=2,
                consensus_valid_candidate_count=2,
                consensus_selection_basis="consensus_candidates_agree",
                consensus_trigger_reason="critical_semantic_risk",
            ),
            _prediction(
                is_correct=True,
                final_answer="6",
                target_answer="6",
                evidence_selection_basis="consensus_runtime_agree",
                consensus_attempted=True,
                consensus_selected=True,
                consensus_overrode=False,
                consensus_previous_answer="6",
                consensus_candidate_count=2,
                consensus_execution_success_count=1,
                consensus_valid_candidate_count=1,
                consensus_selection_basis="consensus_runtime_agree",
                consensus_trigger_reason="fragile_primary_only",
            ),
        ]
    )

    assert metrics["consensus_attempt_rate"] == 1.0
    assert metrics["consensus_selection_rate"] == 1.0
    assert metrics["consensus_override_count"] == 2
    assert metrics["consensus_true_fix_count"] == 1
    assert metrics["consensus_regression_count"] == 1
    assert metrics["consensus_override_accuracy"] == 0.5
    assert metrics["consensus_execution_success_rate"] == 5 / 6
    assert metrics["avg_consensus_candidate_count"] == 2.0


def test_beam_metrics_count_true_fixes_and_regressions_posthoc():
    metrics = aggregate_data_metrics(
        [
            _prediction(
                is_correct=True,
                final_answer="6",
                target_answer="6",
                evidence_selection_basis="beam_candidates_agree",
                beam_attempted=True,
                beam_selected=True,
                beam_overrode=True,
                beam_previous_answer="5",
                beam_candidate_count=3,
                beam_execution_success_count=3,
                beam_valid_candidate_count=2,
                beam_schema_grounding_error_count=1,
                beam_schema_rewrite_count=2,
                beam_schema_rewrite_candidate_count=1,
                beam_schema_rewrite_execution_success_count=1,
                beam_schema_rewrite_valid_count=1,
                beam_selection_basis="beam_candidates_agree",
                beam_trigger_reason="risky_evidence_basis:correlated_verification_agreement",
            ),
            _prediction(
                is_correct=False,
                final_answer="5",
                target_answer="6",
                evidence_selection_basis="beam_compiler_agreement",
                beam_attempted=True,
                beam_selected=True,
                beam_overrode=True,
                beam_previous_answer="6",
                beam_candidate_count=3,
                beam_execution_success_count=2,
                beam_valid_candidate_count=1,
                beam_schema_grounding_error_count=2,
                beam_schema_rewrite_count=3,
                beam_schema_rewrite_candidate_count=2,
                beam_schema_rewrite_execution_success_count=1,
                beam_schema_rewrite_valid_count=0,
                beam_selection_basis="beam_compiler_agreement",
                beam_trigger_reason="critical_semantic_risk",
            ),
            _prediction(
                is_correct=True,
                final_answer="6",
                target_answer="6",
                evidence_selection_basis="beam_runtime_agree",
                beam_attempted=True,
                beam_selected=True,
                beam_overrode=False,
                beam_previous_answer="6",
                beam_candidate_count=3,
                beam_execution_success_count=1,
                beam_valid_candidate_count=1,
                beam_selection_basis="beam_runtime_agree",
                beam_trigger_reason="fragile_weak_runtime_evidence",
            ),
        ]
    )

    assert metrics["beam_attempt_rate"] == 1.0
    assert metrics["beam_selection_rate"] == 1.0
    assert metrics["beam_override_count"] == 2
    assert metrics["beam_true_fix_count"] == 1
    assert metrics["beam_regression_count"] == 1
    assert metrics["beam_override_accuracy"] == 0.5
    assert metrics["beam_execution_success_rate"] == 6 / 9
    assert metrics["avg_beam_candidate_count"] == 3.0
    assert metrics["beam_schema_grounding_error_count"] == 3
    assert metrics["beam_schema_rewrite_count"] == 5
    assert metrics["beam_schema_rewrite_candidate_count"] == 3
    assert metrics["beam_schema_rewrite_execution_success_count"] == 2
    assert metrics["beam_schema_rewrite_valid_count"] == 1
    assert metrics["beam_schema_rewrite_execution_success_rate"] == 2 / 3
    assert metrics["beam_schema_rewrite_valid_rate"] == 1 / 3
    assert metrics["avg_beam_schema_rewrite_count"] == 5 / 3


def test_portfolio_variant_metrics_count_true_fixes_regressions_and_sql():
    metrics = aggregate_data_metrics(
        [
            _prediction(
                is_correct=True,
                final_answer="6",
                target_answer="6",
                portfolio_overrode=True,
                portfolio_selected_source="simple_alternate",
                portfolio_variant_selected=True,
                portfolio_variant_id="portfolio_v2_e6",
                portfolio_variant_features=["sql_dual_verifier"],
                portfolio_selection={"previous_answer": "5"},
                sql_verifier_attempted=True,
                sql_verifier_status="agreed",
                sql_verifier_agrees_with_selected=True,
            ),
            _prediction(
                is_correct=False,
                final_answer="5",
                target_answer="6",
                portfolio_overrode=True,
                portfolio_selected_source="compiler",
                portfolio_variant_selected=True,
                portfolio_variant_id="portfolio_v2_e6",
                portfolio_variant_features=["sql_dual_verifier"],
                portfolio_selection={"previous_answer": "6"},
                portfolio_variant_guard_flags=["alternate_case_sensitive_categorical_match"],
                sql_verifier_attempted=True,
                sql_verifier_status="disagreed",
                sql_verifier_agrees_with_selected=False,
            ),
        ]
    )

    assert metrics["portfolio_override_count"] == 2
    assert metrics["portfolio_true_fix_count"] == 1
    assert metrics["portfolio_regression_count"] == 1
    assert metrics["portfolio_variant_selected_count"] == 2
    assert metrics["portfolio_variant_true_fix_count"] == 1
    assert metrics["portfolio_variant_regression_count"] == 1
    assert metrics["portfolio_variant_counts"] == {"portfolio_v2_e6": 2}
    assert metrics["portfolio_variant_feature_counts"] == {"sql_dual_verifier": 2}
    assert metrics["portfolio_variant_guard_counts"] == {"alternate_case_sensitive_categorical_match": 1}
    assert metrics["sql_verifier_attempt_rate"] == 1.0
    assert metrics["sql_verifier_agreement_rate"] == 0.5


def test_multisupport_audit_metrics_count_true_fixes_regressions_and_remaining_false_multi_support():
    metrics = aggregate_data_metrics(
        [
            _prediction(
                is_correct=True,
                final_answer="6",
                target_answer="6",
                evidence_selection_basis="multisupport_audit_simple_repair",
                evidence_tier="finite_support",
                multisupport_audit_applicable=True,
                multisupport_audit_risk_level="critical",
                multisupport_audit_flags=["suspicious_missingness_count", "zero_row_filter_agreement"],
                multisupport_demoted=True,
                multisupport_repair_triggered=True,
                multisupport_repair_selected=True,
                multisupport_previous_answer="0",
                multisupport_selected_answer="6",
            ),
            _prediction(
                is_correct=False,
                final_answer="0",
                target_answer="6",
                evidence_selection_basis="multisupport_audit_simple_repair",
                evidence_tier="finite_support",
                multisupport_audit_applicable=True,
                multisupport_audit_risk_level="high",
                multisupport_audit_flags=["unique_wrong_level_risk"],
                multisupport_demoted=True,
                multisupport_repair_triggered=True,
                multisupport_repair_selected=True,
                multisupport_previous_answer="6",
                multisupport_selected_answer="0",
            ),
            _prediction(
                is_correct=False,
                final_answer="5",
                target_answer="6",
                evidence_selection_basis="primary_and_independent_verification_agree",
                evidence_tier="multi_support",
                multisupport_audit_applicable=False,
                multisupport_audit_risk_level="none",
            ),
        ]
    )

    assert metrics["multisupport_audit_applicable_rate"] == 2 / 3
    assert metrics["multisupport_audit_high_risk_rate"] == 1.0
    assert metrics["multisupport_audit_demotion_rate"] == 1.0
    assert metrics["multisupport_repair_trigger_rate"] == 2 / 3
    assert metrics["multisupport_repair_selected_count"] == 2
    assert metrics["multisupport_audit_true_fix_count"] == 1
    assert metrics["multisupport_audit_regression_count"] == 1
    assert metrics["false_multisupport_remaining_count"] == 1
    assert metrics["multisupport_audit_flag_counts"] == {
        "suspicious_missingness_count": 1,
        "zero_row_filter_agreement": 1,
        "unique_wrong_level_risk": 1,
    }
