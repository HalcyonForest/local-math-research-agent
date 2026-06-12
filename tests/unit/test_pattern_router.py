from __future__ import annotations

from langgraph_math_research_agent.graph.pattern_discovery import pattern_discovery_applicability


def test_sequence_problem_routes_to_pattern_discovery():
    route = pattern_discovery_applicability("Find a sequence pattern.", {"problem_types": ["sequence_sum"], "confidence": 0.7}, {}, {})
    assert route["pattern_applicable"] is True
    assert "sequence" in route["pattern_types"]


def test_digit_divisibility_routes_to_modular_pattern():
    route = pattern_discovery_applicability(
        "Find a multiple using only digits.",
        {"problem_types": ["digit_divisibility"], "confidence": 0.8},
        {"route": "strategy_first"},
        {},
    )
    assert route["pattern_applicable"] is True
    assert "digit_constraints" in route["pattern_types"]


def test_high_confidence_tool_skips_pattern_discovery():
    route = pattern_discovery_applicability(
        "Find a sequence pattern.",
        {"problem_types": ["sequence_sum"], "confidence": 0.7},
        {"route": "tool_first"},
        {"status": "ok", "answer": "4", "confidence": 0.95},
    )
    assert route["pattern_applicable"] is False


def test_simple_arithmetic_skips_pattern_discovery():
    route = pattern_discovery_applicability("2+2", {"problem_types": ["arithmetic"], "confidence": 0.9}, {}, {})
    assert route["pattern_applicable"] is False


def test_unknown_without_signals_skips_pattern_discovery():
    route = pattern_discovery_applicability("A vague puzzle.", {"domain": "unknown", "problem_types": ["unknown"], "confidence": 0.1}, {}, {})
    assert route["pattern_applicable"] is False
