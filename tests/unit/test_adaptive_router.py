from __future__ import annotations

from langgraph_math_research_agent.graph.adaptive_router import adaptive_route


def test_tool_verified_routes_tool_first_without_strategy():
    route = adaptive_route(
        "Compute a cylinder height.",
        {"domain": "geometry", "problem_types": ["geometry_formula"], "confidence": 0.8},
        [{"kind": "cylinder_height"}],
        {"status": "ok", "answer": "5", "confidence": 0.95},
    )
    assert route["route"] == "tool_first"
    assert route["max_strategy_cards"] == 0
    assert route["strategy_applicable"] is False
    assert route["enable_protocols"] is False


def test_non_toolable_routes_strategy_first():
    route = adaptive_route(
        "Prove a pattern for a sequence.",
        {"domain": "algebra", "problem_types": ["sequence_sum"], "confidence": 0.6},
        [],
        {"status": "not_applicable"},
    )
    assert route["route"] == "strategy_first"
    assert route["max_strategy_cards"] <= 2
    assert route["strategy_applicable"] is True


def test_partial_tool_routes_tool_then_strategy():
    route = adaptive_route(
        "Find a divisibility constraint.",
        {"domain": "number_theory", "problem_types": ["digit_divisibility"], "confidence": 0.8},
        [{"kind": "digit_multiple"}],
        {"status": "no_answer"},
    )
    assert route["route"] == "tool_then_strategy"
    assert route["max_strategy_cards"] == 1


def test_unknown_low_confidence_uses_at_most_one_strategy():
    route = adaptive_route(
        "A strange abstract puzzle.",
        {"domain": "unknown", "problem_types": ["unknown"], "confidence": 0.25},
        [],
        {"status": "not_applicable"},
    )
    assert route["route"] == "strategy_first"
    assert route["max_strategy_cards"] <= 1


def test_router_ignores_target_answer_if_present():
    classification = {"domain": "algebra", "problem_types": ["sequence_sum"], "confidence": 0.6, "target_answer": "999"}
    route = adaptive_route("Sequence problem", classification, [], {"status": "not_applicable"})
    assert "999" not in str(route)
