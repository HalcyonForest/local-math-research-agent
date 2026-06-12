from __future__ import annotations

from langgraph_math_research_agent.graph.strategy_context import build_strategy_context
from langgraph_math_research_agent.memory.strategy_store import StrategyStore


def test_strategy_context_includes_card_names_and_is_bounded():
    cards = StrategyStore.load_dir().top_k(
        "Find the least multiple with digits 0 and 2.",
        {"domain": "number_theory", "problem_types": ["digit_divisibility"]},
        k=5,
    )
    context = build_strategy_context(cards, max_chars=900)
    assert "Use these strategies selectively" in context
    assert len(context) <= 900
    assert any(card["name"] in context for card in cards)


def test_empty_strategy_context_is_quiet():
    assert build_strategy_context([]) == ""


def test_minimal_strategy_context_is_more_compact_than_standard():
    cards = StrategyStore.load_dir().top_k(
        "Find the least multiple with digits 0 and 2.",
        {"domain": "number_theory", "problem_types": ["digit_divisibility"]},
        k=2,
    )
    standard = build_strategy_context(cards, style="standard")
    minimal = build_strategy_context(cards, style="minimal")
    assert len(minimal) < len(standard)
    assert "Output exactly: Final answer" in minimal


def test_names_only_context_does_not_dump_procedures():
    cards = StrategyStore.load_dir().top_k(
        "Find a sequence pattern.",
        {"domain": "algebra", "problem_types": ["sequence_sum"]},
        k=1,
        query_terms=["try_small_cases"],
    )
    context = build_strategy_context(cards, style="names_only")
    assert "Potential strategy labels only" in context
    assert "Procedure:" not in context
