from __future__ import annotations

from langgraph_math_research_agent.graph.strategy_orchestrator import strategy_orchestrator


def test_orchestrator_selects_number_theory():
    plan = strategy_orchestrator(
        "Find the least positive integer multiple using only digits 0 and 2.",
        {"domain": "number_theory", "problem_types": ["digit_divisibility"]},
        enabled_banks=["research_paradigms", "olympiad_techniques"],
    )
    assert "number_theory" in plan["preferred_domains"]
    assert plan["desired_strategy_mix"]["olympiad_techniques"] > 0


def test_orchestrator_uses_fewer_cards_for_high_confidence_tool():
    plan = strategy_orchestrator(
        "Compute 2+2.",
        {"domain": "algebra", "problem_types": ["arithmetic"]},
        tool_plan_status="ok",
        max_strategy_cards=5,
    )
    assert plan["max_strategy_cards"] <= 3


def test_wrong_domain_control_excludes_problem_domain():
    plan = strategy_orchestrator(
        "Find a divisibility remainder.",
        {"domain": "number_theory", "problem_types": ["modular_arithmetic"]},
        control="wrong_domain",
    )
    assert "number_theory" in plan["avoid"]
    assert "number_theory" not in plan["preferred_domains"]


def test_strict_profile_limits_research_paradigms():
    plan = strategy_orchestrator(
        "Find a pattern in a sequence.",
        {"domain": "algebra", "problem_types": ["sequence_sum"]},
        enabled_banks=["research_paradigms"],
        selection_profile="strict",
        max_strategy_cards=5,
    )
    assert plan["desired_strategy_mix"]["research_paradigms"] == 1
    assert plan["max_strategy_cards"] == 1
    assert "try_small_cases" in plan["retrieval_queries"]
