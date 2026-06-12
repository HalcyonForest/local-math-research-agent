from __future__ import annotations

import pytest

from langgraph_math_research_agent.memory.strategy_cards import StrategyCard


def _valid_payload() -> dict:
    return {
        "strategy_id": "x",
        "name": "X",
        "bank": "research_paradigms",
        "domain": "general",
        "technique_type": "research_paradigm",
        "when_to_use": ["when useful"],
        "signals": ["signal"],
        "key_questions": ["question"],
        "procedure": ["step"],
        "anti_patterns": ["avoid"],
        "example_sketch": "example",
        "tags": ["tag"],
        "difficulty": 2,
        "token_budget": 80,
    }


def test_strategy_card_loads_and_serializes():
    card = StrategyCard.from_dict(_valid_payload())
    assert card.strategy_id == "x"
    assert card.to_dict()["signals"] == ["signal"]


def test_invalid_strategy_card_fails_clearly():
    payload = _valid_payload()
    payload["signals"] = []
    with pytest.raises(ValueError, match="signals"):
        StrategyCard.from_dict(payload)
