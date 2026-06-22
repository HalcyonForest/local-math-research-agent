from __future__ import annotations

from langgraph_math_research_agent.data_analysis.scoring import score_data_prediction


def aggregate_data_metrics(predictions: list[dict]) -> dict:
    n = len(predictions)
    if n == 0:
        return {}
    executed = [p for p in predictions if p.get("code_execution_status") not in {None, "not_run", "no_code"}]
    passed = [p for p in predictions if p.get("code_execution_passed")]
    verification_executed = [p for p in predictions if p.get("verification_execution_status") not in {None, "not_run", "no_code"}]
    verification_passed = [p for p in predictions if p.get("independent_verification_passed")]
    evidence_supported = [p for p in predictions if p.get("evidence_supported")]
    evidence_selected = [p for p in predictions if p.get("evidence_selection_basis") not in {None, "llm_only"}]
    independent_verified_basis = {"primary_and_independent_verification_agree", "compiler_and_runtime_agree"}
    executed_supported_basis = {
        "executed_primary_code",
        "primary_and_independent_verification_agree",
        "correlated_verification_agreement",
        "independent_verification_override",
        "compiler_and_runtime_agree",
        "portfolio_compiler_type_repair",
        "portfolio_compiler_correlated_repair",
        "portfolio_compiler_simple_agree",
        "portfolio_simple_semantic_repair",
        "portfolio_simple_fragile_repair",
        "portfolio_simple_failed_runtime_repair",
        "failed_only_simple_repair",
        "consensus_candidates_agree",
        "consensus_runtime_agree",
        "consensus_single_valid_failed_runtime",
        "beam_candidates_agree",
        "beam_runtime_agree",
        "beam_compiler_agreement",
        "beam_single_valid_failed_runtime",
        "beam_fragile_clean_multisupport_agree",
        "audited_multi_support_risk",
        "multisupport_audit_simple_repair",
    }
    research_verified = [p for p in predictions if p.get("is_correct") and p.get("evidence_selection_basis") in independent_verified_basis]
    executed_supported_correct = [
        p
        for p in predictions
        if p.get("is_correct")
        and p.get("evidence_tier") in {"finite_support", "multi_support"}
        and p.get("evidence_selection_basis") in executed_supported_basis
    ]
    independent_verified_correct = [p for p in predictions if p.get("is_correct") and p.get("evidence_selection_basis") in independent_verified_basis]
    compiler_runtime_agreement_correct = [p for p in predictions if p.get("is_correct") and p.get("evidence_selection_basis") == "compiler_and_runtime_agree"]
    expert_contexts = [p for p in predictions if p.get("expert_card_count", 0) > 0]
    compiler_applicable = [p for p in predictions if p.get("compiler_candidate_count", 0) > 0]
    compiler_selected = [p for p in predictions if p.get("compiler_selected")]
    compiler_selected_correct = [
        p
        for p in compiler_selected
        if score_data_prediction(p.get("compiler_answer"), p.get("target_answer")).get("is_correct")
    ]
    compiler_successes = sum(p.get("compiler_execution_success_count", 0) for p in predictions)
    compiler_candidates = sum(p.get("compiler_candidate_count", 0) for p in predictions)
    compiler_agreements = [p for p in predictions if p.get("compiler_agrees_with_llm") is True]
    compiler_compared = [p for p in predictions if p.get("compiler_agrees_with_llm") is not None]
    playbook_selected = [p for p in predictions if p.get("selected_playbook_ids")]
    playbook_with_obligations = [p for p in predictions if p.get("selected_playbook_ids")]
    portfolio_overrides = [p for p in predictions if p.get("portfolio_overrode")]
    portfolio_true_fixes = [
        p
        for p in portfolio_overrides
        if p.get("is_correct")
        and not score_data_prediction((p.get("portfolio_selection") or {}).get("previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    portfolio_true_regressions = [
        p
        for p in portfolio_overrides
        if not p.get("is_correct")
        and score_data_prediction((p.get("portfolio_selection") or {}).get("previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    portfolio_variant_selected = [p for p in predictions if p.get("portfolio_variant_selected")]
    portfolio_variant_true_fixes = [
        p
        for p in portfolio_variant_selected
        if p.get("is_correct")
        and not score_data_prediction((p.get("portfolio_selection") or {}).get("previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    portfolio_variant_regressions = [
        p
        for p in portfolio_variant_selected
        if not p.get("is_correct")
        and score_data_prediction((p.get("portfolio_selection") or {}).get("previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    sql_attempted = [p for p in predictions if p.get("sql_verifier_attempted")]
    sql_agree = [p for p in sql_attempted if p.get("sql_verifier_agrees_with_selected") is True]
    consensus_attempts = [p for p in predictions if p.get("consensus_attempted")]
    consensus_selected = [p for p in predictions if p.get("consensus_selected")]
    consensus_overrides = [p for p in predictions if p.get("consensus_overrode")]
    consensus_true_fixes = [
        p
        for p in consensus_overrides
        if p.get("is_correct")
        and not score_data_prediction(p.get("consensus_previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    consensus_regressions = [
        p
        for p in consensus_overrides
        if not p.get("is_correct")
        and score_data_prediction(p.get("consensus_previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    consensus_candidate_count = sum(p.get("consensus_candidate_count", 0) for p in predictions)
    consensus_success_count = sum(p.get("consensus_execution_success_count", 0) for p in predictions)
    beam_attempts = [p for p in predictions if p.get("beam_attempted")]
    beam_selected = [p for p in predictions if p.get("beam_selected")]
    beam_overrides = [p for p in predictions if p.get("beam_overrode")]
    beam_true_fixes = [
        p
        for p in beam_overrides
        if p.get("is_correct")
        and not score_data_prediction(p.get("beam_previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    beam_regressions = [
        p
        for p in beam_overrides
        if not p.get("is_correct")
        and score_data_prediction(p.get("beam_previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    beam_candidate_count = sum(p.get("beam_candidate_count", 0) for p in predictions)
    beam_success_count = sum(p.get("beam_execution_success_count", 0) for p in predictions)
    beam_schema_rewrite_candidate_count = sum(p.get("beam_schema_rewrite_candidate_count", 0) for p in predictions)
    beam_schema_rewrite_success_count = sum(p.get("beam_schema_rewrite_execution_success_count", 0) for p in predictions)
    beam_schema_rewrite_valid_count = sum(p.get("beam_schema_rewrite_valid_count", 0) for p in predictions)
    multisupport_audit_applicable = [p for p in predictions if p.get("multisupport_audit_applicable")]
    multisupport_audit_high_risk = [
        p for p in multisupport_audit_applicable if p.get("multisupport_audit_risk_level") in {"high", "critical"}
    ]
    multisupport_demoted = [p for p in predictions if p.get("multisupport_demoted")]
    multisupport_repair_triggered = [p for p in predictions if p.get("multisupport_repair_triggered")]
    multisupport_repair_selected = [p for p in predictions if p.get("multisupport_repair_selected")]
    multisupport_true_fixes = [
        p
        for p in multisupport_repair_selected
        if p.get("is_correct")
        and not score_data_prediction(p.get("multisupport_previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    multisupport_regressions = [
        p
        for p in multisupport_repair_selected
        if not p.get("is_correct")
        and score_data_prediction(p.get("multisupport_previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    false_multisupport_remaining = [
        p for p in predictions if not p.get("is_correct") and p.get("evidence_tier") == "multi_support"
    ]
    step_tool_predictions = [p for p in predictions if p.get("step_plan")]
    step_validation_critical = [
        p for p in step_tool_predictions if (p.get("step_validation_report") or {}).get("critical")
    ]
    simple_alternate_attempts = [p for p in predictions if p.get("simple_alternate_attempted")]
    failed_only_attempts = [p for p in predictions if p.get("failed_only_repair_attempted")]
    failed_only_selected = [p for p in predictions if p.get("failed_only_repair_selected")]
    failed_only_true_fixes = [
        p
        for p in failed_only_selected
        if p.get("is_correct")
        and not score_data_prediction(p.get("failed_only_previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    failed_only_regressions = [
        p
        for p in failed_only_selected
        if not p.get("is_correct")
        and score_data_prediction(p.get("failed_only_previous_answer"), p.get("target_answer")).get("is_correct")
    ]
    return {
        "num_examples": n,
        "accuracy": sum(1 for p in predictions if p.get("is_correct")) / n,
        "verified_accuracy": sum(1 for p in predictions if p.get("is_correct") and p.get("is_verified")) / n,
        "executed_supported_accuracy": len(executed_supported_correct) / n,
        "independent_verified_accuracy": len(independent_verified_correct) / n,
        "compiler_runtime_agreement_accuracy": len(compiler_runtime_agreement_correct) / n,
        "format_pass_rate": sum(1 for p in predictions if p.get("format_pass")) / n,
        "avg_llm_calls": sum(p.get("llm_calls", 0) for p in predictions) / n,
        "avg_tool_calls": sum(p.get("tool_calls", 0) for p in predictions) / n,
        "avg_latency_sec": sum(p.get("latency_sec", 0.0) for p in predictions) / n,
        "code_execution_rate": len(executed) / n,
        "code_execution_success_rate": len(passed) / max(1, len(executed)),
        "independent_verification_rate": len(verification_executed) / n,
        "independent_verification_pass_rate": len(verification_passed) / max(1, len(verification_executed)),
        "evidence_supported_answer_rate": len(evidence_supported) / n,
        "evidence_selection_rate": len(evidence_selected) / n,
        "analysis_plan_rate": sum(1 for p in predictions if p.get("analysis_plan_present")) / n,
        "compiler_applicable_rate": len(compiler_applicable) / n,
        "compiler_selection_rate": len(compiler_selected) / n,
        "compiler_execution_success_rate": compiler_successes / max(1, compiler_candidates),
        "compiler_supported_accuracy": len(compiler_selected_correct) / max(1, len(compiler_selected)),
        "compiler_selected_accuracy": len(compiler_selected_correct) / max(1, len(compiler_selected)),
        "compiler_llm_agreement_rate": len(compiler_agreements) / max(1, len(compiler_compared)),
        "avg_compiler_candidate_count": compiler_candidates / n,
        "compiler_intent_counts": _counts(intent for p in predictions for intent in p.get("compiler_intents", [])),
        "compiler_selection_basis_counts": _counts(p.get("compiler_selection_basis") or "none" for p in predictions),
        "expert_card_injection_rate": len(expert_contexts) / n,
        "avg_expert_card_count": sum(p.get("expert_card_count", 0) for p in predictions) / n,
        "avg_expert_context_chars": sum(p.get("expert_context_chars", 0) for p in predictions) / n,
        "playbook_selection_rate": len(playbook_selected) / n,
        "avg_playbook_context_chars": sum(p.get("playbook_context_chars", 0) for p in predictions) / n,
        "playbook_obligation_pass_rate": sum(1 for p in playbook_with_obligations if p.get("playbook_obligation_passed")) / max(1, len(playbook_with_obligations)),
        "playbook_repair_rate": sum(1 for p in predictions if p.get("playbook_repair_triggered")) / n,
        "selected_playbook_frequency": _counts(playbook_id for p in predictions for playbook_id in p.get("selected_playbook_ids", [])),
        "playbook_task_type_counts": _counts(task_type for p in predictions for task_type in (p.get("task_type_report") or {}).get("task_types", [])),
        "playbook_control_counts": _counts(p.get("playbook_control") or "none" for p in predictions),
        "grounding_probe_rate": sum(1 for p in predictions if p.get("grounding_probe")) / n,
        "step_plan_rate": len(step_tool_predictions) / n,
        "step_outputs_present_rate": sum(1 for p in step_tool_predictions if p.get("step_outputs_present")) / max(1, len(step_tool_predictions)),
        "step_validation_pass_rate": sum(1 for p in step_tool_predictions if p.get("step_validation_passed")) / max(1, len(step_tool_predictions)),
        "step_validation_critical_rate": len(step_validation_critical) / max(1, len(step_tool_predictions)),
        "required_operation_pass_rate": sum(1 for p in step_tool_predictions if p.get("step_required_operation_passed")) / max(1, len(step_tool_predictions)),
        "zero_row_filter_warning_rate": sum(p.get("zero_row_filter_warning_count", 0) for p in predictions) / n,
        "step_validation_failure_counts": _counts(
            step for p in predictions for step in p.get("step_validation_failed_steps", [])
        ),
        "hypothesis_ledger_rate": sum(1 for p in predictions if p.get("hypothesis_count", 0) > 0) / n,
        "research_verified_accuracy": len(research_verified) / n,
        "repair_attempt_rate": sum(1 for p in predictions if p.get("repair_attempted")) / n,
        "repair_success_rate": sum(1 for p in predictions if p.get("repair_success")) / max(1, sum(1 for p in predictions if p.get("repair_attempted"))),
        "correlated_verification_count": sum(1 for p in predictions if p.get("correlated_verification_risk")),
        "false_agreement_risk_count": sum(1 for p in predictions if p.get("correlated_verification_risk")),
        "semantic_risk_counts": _counts(flag for p in predictions for flag in p.get("semantic_risk_flags", [])),
        "simple_alternate_execution_rate": len(simple_alternate_attempts) / n,
        "simple_alternate_success_rate": sum(1 for p in simple_alternate_attempts if p.get("simple_alternate_execution_passed")) / max(1, len(simple_alternate_attempts)),
        "failed_only_repair_attempt_rate": len(failed_only_attempts) / n,
        "failed_only_repair_success_rate": len(failed_only_selected) / max(1, len(failed_only_attempts)),
        "failed_only_repair_selected_count": len(failed_only_selected),
        "failed_only_true_fix_count": len(failed_only_true_fixes),
        "failed_only_regression_count": len(failed_only_regressions),
        "failed_only_override_accuracy": sum(1 for p in failed_only_selected if p.get("is_correct")) / max(1, len(failed_only_selected)),
        "failed_only_abstain_count": len(failed_only_attempts) - len(failed_only_selected),
        "portfolio_override_count": len(portfolio_overrides),
        "portfolio_override_source_counts": _counts(p.get("portfolio_selected_source") or "none" for p in portfolio_overrides),
        "portfolio_override_accuracy": sum(1 for p in portfolio_overrides if p.get("is_correct")) / max(1, len(portfolio_overrides)),
        "portfolio_true_fix_count": len(portfolio_true_fixes),
        "portfolio_regression_count": len(portfolio_true_regressions),
        "avg_portfolio_candidate_count": sum(p.get("portfolio_candidate_count", 0) for p in predictions) / n,
        "portfolio_variant_selected_count": len(portfolio_variant_selected),
        "portfolio_variant_selection_rate": len(portfolio_variant_selected) / n,
        "portfolio_variant_true_fix_count": len(portfolio_variant_true_fixes),
        "portfolio_variant_regression_count": len(portfolio_variant_regressions),
        "portfolio_variant_noop_override_count": sum(1 for p in predictions if p.get("portfolio_variant_noop_override")),
        "portfolio_variant_guard_counts": _counts(flag for p in predictions for flag in p.get("portfolio_variant_guard_flags", [])),
        "portfolio_variant_counts": _counts(p.get("portfolio_variant_id") or "none" for p in predictions),
        "portfolio_variant_feature_counts": _counts(feature for p in predictions for feature in p.get("portfolio_variant_features", [])),
        "portfolio_variant_abstain_reason_counts": _counts(p.get("portfolio_variant_abstained_reason") or "none" for p in predictions),
        "sql_verifier_attempt_rate": len(sql_attempted) / n,
        "sql_verifier_agreement_rate": len(sql_agree) / max(1, len(sql_attempted)),
        "sql_verifier_attempt_count": len(sql_attempted),
        "sql_verifier_agreement_count": len(sql_agree),
        "sql_verifier_status_counts": _counts(p.get("sql_verifier_status") or "none" for p in predictions),
        "consensus_attempt_rate": len(consensus_attempts) / n,
        "consensus_selection_rate": len(consensus_selected) / n,
        "consensus_override_count": len(consensus_overrides),
        "consensus_override_accuracy": sum(1 for p in consensus_overrides if p.get("is_correct")) / max(1, len(consensus_overrides)),
        "consensus_true_fix_count": len(consensus_true_fixes),
        "consensus_regression_count": len(consensus_regressions),
        "consensus_execution_success_rate": consensus_success_count / max(1, consensus_candidate_count),
        "avg_consensus_candidate_count": consensus_candidate_count / n,
        "avg_consensus_valid_candidate_count": sum(p.get("consensus_valid_candidate_count", 0) for p in predictions) / n,
        "consensus_basis_counts": _counts(p.get("consensus_selection_basis") or "none" for p in predictions),
        "consensus_trigger_counts": _counts(p.get("consensus_trigger_reason") or "none" for p in predictions),
        "beam_attempt_rate": len(beam_attempts) / n,
        "beam_selection_rate": len(beam_selected) / n,
        "beam_override_count": len(beam_overrides),
        "beam_override_accuracy": sum(1 for p in beam_overrides if p.get("is_correct")) / max(1, len(beam_overrides)),
        "beam_true_fix_count": len(beam_true_fixes),
        "beam_regression_count": len(beam_regressions),
        "beam_execution_success_rate": beam_success_count / max(1, beam_candidate_count),
        "avg_beam_candidate_count": beam_candidate_count / n,
        "avg_beam_valid_candidate_count": sum(p.get("beam_valid_candidate_count", 0) for p in predictions) / n,
        "beam_schema_grounding_error_count": sum(p.get("beam_schema_grounding_error_count", 0) for p in predictions),
        "beam_schema_rewrite_count": sum(p.get("beam_schema_rewrite_count", 0) for p in predictions),
        "beam_schema_rewrite_candidate_count": beam_schema_rewrite_candidate_count,
        "beam_schema_rewrite_execution_success_count": beam_schema_rewrite_success_count,
        "beam_schema_rewrite_valid_count": beam_schema_rewrite_valid_count,
        "beam_schema_rewrite_execution_success_rate": beam_schema_rewrite_success_count / max(1, beam_schema_rewrite_candidate_count),
        "beam_schema_rewrite_valid_rate": beam_schema_rewrite_valid_count / max(1, beam_schema_rewrite_candidate_count),
        "avg_beam_schema_rewrite_count": sum(p.get("beam_schema_rewrite_count", 0) for p in predictions) / n,
        "beam_trigger_counts": _counts(p.get("beam_trigger_reason") or "none" for p in predictions),
        "beam_selection_basis_counts": _counts(p.get("beam_selection_basis") or "none" for p in predictions),
        "multisupport_audit_applicable_rate": len(multisupport_audit_applicable) / n,
        "multisupport_audit_high_risk_rate": len(multisupport_audit_high_risk) / max(1, len(multisupport_audit_applicable)),
        "multisupport_audit_demotion_rate": len(multisupport_demoted) / max(1, len(multisupport_audit_applicable)),
        "multisupport_repair_trigger_rate": len(multisupport_repair_triggered) / n,
        "multisupport_repair_selected_count": len(multisupport_repair_selected),
        "multisupport_audit_true_fix_count": len(multisupport_true_fixes),
        "multisupport_audit_regression_count": len(multisupport_regressions),
        "false_multisupport_remaining_count": len(false_multisupport_remaining),
        "multisupport_audit_flag_counts": _counts(
            flag for p in predictions for flag in p.get("multisupport_audit_flags", [])
        ),
        "multisupport_audit_risk_counts": _counts(
            p.get("multisupport_audit_risk_level") or "none" for p in predictions
        ),
        "avg_data_artifact_count": sum(p.get("data_artifact_count", 0) for p in predictions) / n,
        "avg_research_artifact_count": sum(p.get("research_artifact_count", 0) for p in predictions) / n,
        "avg_hypothesis_count": sum(p.get("hypothesis_count", 0) for p in predictions) / n,
        "answer_source_counts": _counts(p.get("evidence_selection_basis") or "none" for p in predictions),
        "evidence_tier_counts": _counts(p.get("evidence_tier") or "none" for p in predictions),
        "expert_card_control_counts": _counts(p.get("expert_card_control") or "none" for p in predictions),
        "selected_expert_card_frequency": _counts(card_id for p in predictions for card_id in p.get("expert_card_ids", [])),
        "total_runtime_sec": sum(p.get("latency_sec", 0.0) for p in predictions),
    }


def _counts(values) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        counts[str(value)] = counts.get(str(value), 0) + 1
    return counts
