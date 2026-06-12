from __future__ import annotations

from langgraph_math_research_agent.evaluation.metrics import aggregate_metrics


def test_strategy_metrics_include_toolable_split_and_frequency():
    metrics = aggregate_metrics([
        {
            "is_correct": True,
            "is_verified": True,
            "tool_applicable": False,
            "strategy_applicable": True,
            "selected_strategy_ids": ["rp_try_small_cases"],
            "selected_strategy_cards": [{"strategy_id": "rp_try_small_cases", "bank": "research_paradigms", "domain": "general"}],
            "selected_strategy_count": 1,
            "strategy_context_chars": 100,
            "selected_strategy_domains": ["general"],
            "problem_domain": "number_theory",
        }
    ])
    assert metrics["non_toolable_accuracy"] == 1.0
    assert metrics["strategy_non_toolable_accuracy"] == 1.0
    assert metrics["selected_strategy_frequency"]["rp_try_small_cases"] == 1
