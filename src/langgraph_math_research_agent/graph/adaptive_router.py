from __future__ import annotations

from typing import Any


ABSTRACT_TYPES = {
    "unknown",
    "sequence_sum",
    "sequence_term",
    "text_label_selection",
}

PARTIAL_TOOL_STATUSES = {"no_answer", "partial"}


def adaptive_route(
    problem: str,
    classification: dict[str, Any],
    tool_plan: list[dict[str, Any]] | None,
    tool_result: dict[str, Any] | None,
    strategy_plan: dict[str, Any] | None = None,
    budget: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Target-free routing between deterministic tools and compact strategy memory."""
    del problem, strategy_plan, budget
    tool_plan = tool_plan or []
    tool_result = tool_result or {"status": "not_applicable"}
    problem_types = set(classification.get("problem_types") or [])
    domain = str(classification.get("domain") or "unknown")
    confidence = float(classification.get("confidence") or 0.0)

    tool_status = str(tool_result.get("status") or "not_applicable")
    tool_applicable = bool(tool_plan)
    tool_confidence = _tool_confidence(tool_result, tool_plan)
    strategy_applicable = _strategy_applicable(domain, problem_types, tool_applicable, confidence)

    if tool_status == "ok" and tool_result.get("answer") not in {None, ""} and tool_confidence >= 0.85:
        return _route(
            "tool_first",
            tool_confidence,
            0.0,
            tool_applicable,
            False,
            "high-confidence deterministic tool answer; skip strategy context",
            0,
        )

    if tool_applicable and tool_status in PARTIAL_TOOL_STATUSES:
        return _route(
            "tool_then_strategy",
            tool_confidence,
            0.65 if strategy_applicable else 0.25,
            True,
            strategy_applicable,
            "tool was applicable but did not produce a final answer; add compact research strategy",
            1 if strategy_applicable else 0,
        )

    if not tool_applicable and strategy_applicable:
        max_cards = 1 if domain == "unknown" or confidence < 0.45 else 2
        return _route(
            "strategy_first",
            0.0,
            0.75 if max_cards == 2 else 0.45,
            False,
            True,
            "non-toolable or no deterministic tool recognized; use compact research paradigms",
            max_cards,
        )

    return _route(
        "direct_prompt",
        tool_confidence,
        0.0,
        tool_applicable,
        False,
        "no strong tool answer and no confident strategy route",
        0,
    )


def _tool_confidence(tool_result: dict[str, Any], tool_plan: list[dict[str, Any]]) -> float:
    if tool_result.get("status") == "ok":
        return float(tool_result.get("confidence") or 0.9)
    if tool_plan:
        return 0.45
    return 0.0


def _strategy_applicable(domain: str, problem_types: set[str], tool_applicable: bool, confidence: float) -> bool:
    if domain == "unknown":
        return bool(problem_types & ABSTRACT_TYPES) or confidence >= 0.25
    if problem_types == {"arithmetic"} and tool_applicable:
        return False
    return domain in {
        "algebra",
        "number_theory",
        "geometry",
        "probability",
        "combinatorics",
        "precalculus",
        "intermediate_algebra",
        "text_graph",
        "complex",
    }


def _route(
    route: str,
    tool_confidence: float,
    strategy_confidence: float,
    tool_applicable: bool,
    strategy_applicable: bool,
    reason: str,
    max_strategy_cards: int,
) -> dict[str, Any]:
    return {
        "route": route,
        "tool_confidence": round(tool_confidence, 3),
        "strategy_confidence": round(strategy_confidence, 3),
        "tool_applicable": bool(tool_applicable),
        "strategy_applicable": bool(strategy_applicable),
        "reason": reason,
        "max_strategy_cards": max_strategy_cards,
        "enable_protocols": False,
    }
