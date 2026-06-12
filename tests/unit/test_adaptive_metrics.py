from __future__ import annotations

from langgraph_math_research_agent.evaluation.metrics import aggregate_metrics


def test_adaptive_metrics_aggregate_route_counts():
    metrics = aggregate_metrics([
        {"is_correct": True, "is_verified": True, "adaptive_route": "tool_first", "strategy_injected": False, "selected_strategy_count": 0, "tool_applicable": True},
        {"is_correct": False, "is_verified": False, "adaptive_route": "strategy_first", "strategy_injected": True, "selected_strategy_count": 2, "tool_applicable": False},
    ])
    assert metrics["adaptive_route_counts"] == {"tool_first": 1, "strategy_first": 1}
    assert metrics["tool_first_accuracy"] == 1.0
    assert metrics["strategy_first_accuracy"] == 0.0
    assert metrics["strategy_injection_rate"] == 0.5
    assert metrics["avg_adaptive_strategy_count"] == 1.0
