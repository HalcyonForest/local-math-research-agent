from __future__ import annotations

from langgraph_math_research_agent.memory.strategy_store import StrategyStore


def test_strategy_store_loads_full_directory():
    store = StrategyStore.load_dir()
    assert len(store.cards) >= 50
    assert store.query(domains=["algebra"])


def test_strategy_store_query_by_signal_and_top_k_is_deterministic():
    store = StrategyStore.load_dir()
    signal_cards = store.query(signals=["digits"])
    assert any(card.strategy_id == "nt_digit_constraints" for card in signal_cards)
    classification = {"domain": "number_theory", "problem_types": ["digit_divisibility"]}
    first = store.top_k("Find the least multiple written with digits 0 and 2.", classification, k=3)
    second = store.top_k("Find the least multiple written with digits 0 and 2.", classification, k=3)
    assert [c["strategy_id"] for c in first] == [c["strategy_id"] for c in second]
    assert any(c["strategy_id"] == "nt_digit_constraints" for c in first)


def test_strategy_store_query_terms_affect_ranking():
    store = StrategyStore.load_dir()
    classification = {"domain": "algebra", "problem_types": ["sequence_sum"]}
    top = store.top_k(
        "Find a sequence pattern.",
        classification,
        banks=["research_paradigms"],
        k=1,
        query_terms=["try_small_cases"],
    )
    assert top[0]["strategy_id"] == "rp_try_small_cases"
    assert "query:" in top[0]["retrieval_reason"]
