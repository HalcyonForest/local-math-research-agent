from __future__ import annotations

from langgraph_math_research_agent.evaluation.metrics import aggregate_metrics


def test_protocol_metrics_aggregate():
    metrics = aggregate_metrics([
        {
            "is_correct": True,
            "is_verified": True,
            "format_pass": True,
            "numeric_or_symbolic_pass": True,
            "tool_applicable": False,
            "strategy_applicable": True,
            "protocol_applicable": True,
            "protocol_execution_count": 1,
            "protocol_success_count": 1,
            "protocol_artifact_count": 2,
            "protocol_support_score": 0.62,
            "selection_basis": "protocol_support",
            "selected_protocol_ids": ["try_small_cases_protocol"],
            "candidate_answers": [],
        },
        {
            "is_correct": False,
            "is_verified": False,
            "format_pass": True,
            "numeric_or_symbolic_pass": False,
            "tool_applicable": False,
            "strategy_applicable": True,
            "protocol_applicable": True,
            "protocol_execution_count": 1,
            "protocol_success_count": 0,
            "protocol_artifact_count": 1,
            "protocol_support_score": 0.0,
            "selection_basis": "ambiguous",
            "selected_protocol_ids": ["case_split_protocol"],
            "candidate_answers": [],
        },
    ])
    assert metrics["protocol_applicable_count"] == 2
    assert metrics["protocol_execution_rate"] == 1.0
    assert metrics["protocol_success_rate"] == 0.5
    assert metrics["protocol_selected_count"] == 1
    assert metrics["protocol_non_toolable_accuracy"] == 0.5
