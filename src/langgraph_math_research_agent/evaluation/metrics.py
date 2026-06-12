from __future__ import annotations


def aggregate_metrics(predictions: list[dict]) -> dict:
    n = len(predictions)
    if n == 0:
        return {}
    runtime_predictions = [p for p in predictions if p.get("runtime_is_verified") is not None]
    solved_by_counts: dict[str, int] = {}
    repair_source_counts: dict[str, int] = {}
    selection_basis_counts: dict[str, int] = {}
    strategy_bank_counts: dict[str, int] = {}
    selected_strategy_frequency: dict[str, int] = {}
    protocol_selected_counts: dict[str, int] = {}
    adaptive_route_counts: dict[str, int] = {}
    adaptive_pattern_route_counts: dict[str, int] = {}
    for prediction in predictions:
        key = str(prediction.get("solved_by") or "unknown")
        solved_by_counts[key] = solved_by_counts.get(key, 0) + 1
        repair_source = prediction.get("repair_source")
        if repair_source:
            repair_source_counts[str(repair_source)] = repair_source_counts.get(str(repair_source), 0) + 1
        selection_basis = prediction.get("selection_basis")
        if selection_basis:
            selection_basis_counts[str(selection_basis)] = selection_basis_counts.get(str(selection_basis), 0) + 1
        for strategy_id in prediction.get("selected_strategy_ids", []) or []:
            selected_strategy_frequency[str(strategy_id)] = selected_strategy_frequency.get(str(strategy_id), 0) + 1
        for protocol_id in prediction.get("selected_protocol_ids", []) or []:
            protocol_selected_counts[str(protocol_id)] = protocol_selected_counts.get(str(protocol_id), 0) + 1
        for card in prediction.get("selected_strategy_cards", []) or []:
            bank = str(card.get("bank") or "unknown")
            strategy_bank_counts[bank] = strategy_bank_counts.get(bank, 0) + 1
        adaptive_route = prediction.get("adaptive_route")
        if adaptive_route:
            adaptive_route_counts[str(adaptive_route)] = adaptive_route_counts.get(str(adaptive_route), 0) + 1
        if prediction.get("pattern_applicable") and adaptive_route:
            adaptive_pattern_route_counts[str(adaptive_route)] = adaptive_pattern_route_counts.get(str(adaptive_route), 0) + 1
    selected_evidence_scores = [float(p.get("selected_evidence_score") or 0.0) for p in predictions]
    obligation_rates = [float(p.get("obligation_pass_rate")) for p in predictions if p.get("obligation_pass_rate") is not None]
    checker_applicable = [p for p in predictions if p.get("checker_status") not in {None, "not_applicable"}]
    portfolio_attempted = [p for p in predictions if p.get("portfolio_attempted")]
    toolable = [p for p in predictions if p.get("tool_applicable")]
    non_toolable = [p for p in predictions if not p.get("tool_applicable")]
    strategy_applicable = [p for p in predictions if p.get("strategy_applicable")]
    strategy_non_toolable = [p for p in predictions if p.get("strategy_applicable") and not p.get("tool_applicable")]
    strategy_domain_matches = [
        p for p in predictions
        if p.get("selected_strategy_domains")
        and (p.get("problem_domain") in p.get("selected_strategy_domains") or "general" in p.get("selected_strategy_domains"))
    ]
    protocol_applicable = [p for p in predictions if p.get("protocol_applicable")]
    protocol_executed = [p for p in predictions if p.get("protocol_execution_count", 0) > 0]
    protocol_success = [p for p in predictions if p.get("protocol_success_count", 0) > 0]
    protocol_supported = [p for p in predictions if float(p.get("protocol_support_score") or 0.0) > 0]
    protocol_non_toolable = [p for p in predictions if p.get("protocol_applicable") and not p.get("tool_applicable")]
    adaptive_rows = [p for p in predictions if p.get("adaptive_route")]
    tool_first = [p for p in predictions if p.get("adaptive_route") == "tool_first"]
    strategy_first = [p for p in predictions if p.get("adaptive_route") == "strategy_first"]
    tool_then_strategy = [p for p in predictions if p.get("adaptive_route") == "tool_then_strategy"]
    direct_prompt = [p for p in predictions if p.get("adaptive_route") == "direct_prompt"]
    pattern_applicable = [p for p in predictions if p.get("pattern_applicable")]
    pattern_discovered = [p for p in predictions if p.get("pattern_artifact_count", 0) > 0]
    pattern_supported = [p for p in predictions if p.get("supporting_artifact_ids")]
    pattern_selected = [p for p in predictions if p.get("selection_basis") in {"evidence_tier", "pattern_support"} or p.get("supporting_artifact_ids")]
    pattern_non_toolable = [p for p in predictions if p.get("pattern_applicable") and not p.get("tool_applicable")]
    pattern_heavy = [p for p in predictions if p.get("pattern_types")]
    pattern_failures = sum(
        1
        for p in predictions
        for kind in p.get("pattern_artifact_kinds", []) or []
        if kind == "PatternFailure"
    )
    return {
        "num_examples": n,
        "accuracy": sum(1 for p in predictions if p.get("is_correct")) / n,
        "verified_accuracy": sum(1 for p in predictions if p.get("is_correct") and p.get("is_verified")) / n,
        "runtime_verified_accuracy": (
            None
            if not runtime_predictions
            else sum(1 for p in runtime_predictions if p.get("is_correct") and p.get("runtime_is_verified")) / len(runtime_predictions)
        ),
        "format_pass_rate": sum(1 for p in predictions if p.get("format_pass")) / n,
        "numeric_equivalence_pass_rate": sum(1 for p in predictions if p.get("numeric_or_symbolic_pass")) / n,
        "symbolic_equivalence_pass_rate": sum(1 for p in predictions if p.get("numeric_or_symbolic_pass")) / n,
        "verifier_rejected_correct_answer": sum(1 for p in predictions if p.get("is_correct") and not p.get("is_verified")),
        "verifier_accepted_wrong_answer": sum(1 for p in predictions if p.get("is_verified") and not p.get("is_correct")),
        "avg_llm_calls": sum(p.get("llm_calls", 0) for p in predictions) / n,
        "avg_tool_calls": sum(p.get("tool_calls", 0) for p in predictions) / n,
        "avg_solver_attempts": sum(p.get("solver_attempt_count", 0) for p in predictions) / n,
        "avg_planner_calls": sum(p.get("planner_call_count", 0) for p in predictions) / n,
        "avg_critic_calls": sum(p.get("critic_call_count", 0) for p in predictions) / n,
        "avg_latency_sec": sum(p.get("latency_sec", 0.0) for p in predictions) / n,
        "duplicate_attempt_rate": sum(p.get("duplicate_attempts", 0) for p in predictions) / max(1, sum(max(1, p.get("llm_calls", 0)) for p in predictions)),
        "cache_hit_rate": sum(p.get("cache_hits", 0) for p in predictions) / max(1, sum(max(1, p.get("cache_events", 0)) for p in predictions)),
        "verifier_failures_caught": sum(p.get("verifier_failures", 0) for p in predictions),
        "runtime_verifier_failures_caught": sum(p.get("runtime_verifier_failures", 0) for p in predictions),
        "repair_success_rate": sum(1 for p in predictions if p.get("repair_success")) / max(1, sum(1 for p in predictions if p.get("repairs", 0) > 0)),
        "solved_by_counts": solved_by_counts,
        "repair_source_counts": repair_source_counts,
        "selection_basis_counts": selection_basis_counts,
        "repair_overwrite_count": sum(1 for p in predictions if p.get("repair_overwrote_first_answer")),
        "unsupported_repair_overwrite_count": sum(1 for p in predictions if p.get("unsupported_repair_overwrite")),
        "candidate_count_avg": sum(p.get("candidate_count", 0) for p in predictions) / n,
        "runtime_verified_candidate_rate": sum(
            1
            for p in predictions
            for c in p.get("candidate_answers", [])
            if c.get("runtime_verified")
        ) / max(1, sum(len(p.get("candidate_answers", [])) for p in predictions)),
        "avg_evidence_score": sum(selected_evidence_scores) / n,
        "obligation_pass_rate": (sum(obligation_rates) / len(obligation_rates)) if obligation_rates else 0.0,
        "checker_applicability_rate": len(checker_applicable) / n,
        "checker_success_rate": sum(1 for p in checker_applicable if p.get("checker_status") == "passed") / max(1, len(checker_applicable)),
        "evidence_selected_count": sum(1 for p in predictions if p.get("selection_basis") in {"evidence_score", "obligation_verified"}),
        "majority_selected_count": sum(1 for p in predictions if p.get("selection_basis") == "majority_agreement"),
        "portfolio_success_rate": sum(1 for p in portfolio_attempted if p.get("is_correct")) / max(1, len(portfolio_attempted)),
        "toolable_accuracy": _accuracy(toolable),
        "non_toolable_accuracy": _accuracy(non_toolable),
        "toolable_count": len(toolable),
        "non_toolable_count": len(non_toolable),
        "strategy_applicable_accuracy": _accuracy(strategy_applicable),
        "strategy_applicable_count": len(strategy_applicable),
        "strategy_non_toolable_accuracy": _accuracy(strategy_non_toolable),
        "avg_selected_strategy_count": sum(p.get("selected_strategy_count", 0) for p in predictions) / n,
        "avg_strategy_context_chars": sum(p.get("strategy_context_chars", 0) for p in predictions) / n,
        "strategy_bank_counts": strategy_bank_counts,
        "selected_strategy_frequency": dict(sorted(selected_strategy_frequency.items(), key=lambda item: (-item[1], item[0]))[:25]),
        "strategy_domain_match_rate": len(strategy_domain_matches) / max(1, sum(1 for p in predictions if p.get("selected_strategy_domains"))),
        "protocol_applicable_count": len(protocol_applicable),
        "protocol_execution_rate": len(protocol_executed) / n,
        "protocol_success_rate": len(protocol_success) / max(1, len(protocol_executed)),
        "avg_protocol_artifact_count": sum(p.get("protocol_artifact_count", 0) for p in predictions) / n,
        "avg_protocol_support_score": sum(float(p.get("protocol_support_score") or 0.0) for p in predictions) / n,
        "protocol_supported_candidate_rate": len(protocol_supported) / n,
        "protocol_selected_count": sum(1 for p in predictions if p.get("selection_basis") == "protocol_support"),
        "protocol_non_toolable_accuracy": _accuracy(protocol_non_toolable),
        "selected_protocol_frequency": dict(sorted(protocol_selected_counts.items(), key=lambda item: (-item[1], item[0]))[:25]),
        "adaptive_route_counts": adaptive_route_counts,
        "tool_first_accuracy": _accuracy(tool_first),
        "strategy_first_accuracy": _accuracy(strategy_first),
        "tool_then_strategy_accuracy": _accuracy(tool_then_strategy),
        "direct_prompt_accuracy": _accuracy(direct_prompt),
        "strategy_injection_rate": sum(1 for p in adaptive_rows if p.get("strategy_injected")) / max(1, len(adaptive_rows)),
        "avg_adaptive_strategy_count": (
            sum(p.get("selected_strategy_count", 0) for p in adaptive_rows) / max(1, len(adaptive_rows))
        ),
        "adaptive_non_toolable_accuracy": _accuracy([p for p in adaptive_rows if not p.get("tool_applicable")]),
        "adaptive_toolable_accuracy": _accuracy([p for p in adaptive_rows if p.get("tool_applicable")]),
        "pattern_applicable_count": len(pattern_applicable),
        "pattern_discovery_rate": len(pattern_discovered) / n,
        "avg_pattern_artifact_count": sum(p.get("pattern_artifact_count", 0) for p in predictions) / n,
        "pattern_context_avg_chars": sum(p.get("pattern_context_chars", 0) for p in predictions) / n,
        "pattern_supported_candidate_rate": len(pattern_supported) / n,
        "pattern_selected_count": len(pattern_selected),
        "pattern_runtime_verified_accuracy": _accuracy([p for p in predictions if p.get("runtime_is_verified") and p.get("supporting_artifact_ids")]),
        "pattern_non_toolable_accuracy": _accuracy(pattern_non_toolable),
        "pattern_heavy_accuracy": _accuracy(pattern_heavy),
        "adaptive_pattern_route_counts": adaptive_pattern_route_counts,
        "pattern_failure_rate": pattern_failures / max(1, sum(p.get("pattern_artifact_count", 0) for p in predictions)),
        "total_runtime_sec": sum(p.get("latency_sec", 0.0) for p in predictions),
    }


def _accuracy(rows: list[dict]) -> float | None:
    if not rows:
        return None
    return sum(1 for row in rows if row.get("is_correct")) / len(rows)
