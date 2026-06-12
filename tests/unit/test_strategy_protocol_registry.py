from __future__ import annotations

from langgraph_math_research_agent.graph.strategy_protocol_registry import protocol_registry, select_protocols


def test_registry_contains_mvp_protocols():
    ids = {p.protocol_id for p in protocol_registry()}
    assert "try_small_cases_protocol" in ids
    assert "modular_constraints_protocol" in ids
    assert "case_split_protocol" in ids
    assert "work_backwards_protocol" in ids
    assert "invariant_search_protocol" in ids


def test_registry_selects_by_strategy_id():
    protocols = select_protocols(["modular_arithmetic"], {"domain": "number_theory", "problem_types": []}, max_protocols=1)
    assert protocols[0].protocol_id == "modular_constraints_protocol"


def test_registry_selects_by_classification():
    protocols = select_protocols([], {"domain": "number_theory", "problem_types": ["digit_divisibility"]}, max_protocols=1)
    assert protocols[0].protocol_id in {"modular_constraints_protocol", "work_backwards_protocol"}


def test_unknown_falls_back_cleanly():
    protocols = select_protocols([], {"domain": "unknown", "problem_types": []}, max_protocols=1)
    assert protocols == []


def test_case_split_is_not_broad_fallback():
    protocols = select_protocols([], {"domain": "algebra", "problem_types": ["unknown"], "features": {}}, max_protocols=1)
    assert not protocols or protocols[0].protocol_id != "case_split_protocol"


def test_case_split_requires_explicit_case_signal():
    protocols = select_protocols(
        ["split_into_cases"],
        {"domain": "algebra", "problem_types": ["unknown"], "features": {"signals": ["parity"]}},
        max_protocols=1,
    )
    assert protocols[0].protocol_id == "case_split_protocol"
