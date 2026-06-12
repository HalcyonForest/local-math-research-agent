from __future__ import annotations


def increment_budget(budget: dict, key: str, amount: int = 1) -> dict:
    updated = dict(budget or {})
    used_key = f"{key}_used"
    updated[used_key] = int(updated.get(used_key, 0)) + amount
    return updated


def budget_available(budget: dict, key: str) -> bool:
    return int(budget.get(f"{key}_used", 0)) < int(budget.get(f"max_{key}", 0))


def any_budget_available(budget: dict) -> bool:
    return budget_available(budget, "llm_calls") or budget_available(budget, "tool_calls")
