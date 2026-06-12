from __future__ import annotations

import re
from typing import Any


PATTERN_PROBLEM_TYPES = {
    "sequence_sum",
    "sequence_term",
    "digit_divisibility",
    "modular_arithmetic",
    "probability_enumeration",
    "roots_of_unity",
    "max_min_check",
    "unknown",
}


def pattern_discovery_applicability(
    problem: str,
    classification: dict[str, Any],
    adaptive_route: dict[str, Any] | None = None,
    tool_result: dict[str, Any] | None = None,
    *,
    max_pattern_tools: int = 3,
) -> dict[str, Any]:
    lower = (problem or "").lower()
    adaptive_route = adaptive_route or {}
    tool_result = tool_result or {}
    problem_types = set(classification.get("problem_types") or [])
    confidence = float(classification.get("confidence") or 0.0)
    route = adaptive_route.get("route")
    tool_solved = tool_result.get("status") == "ok" and tool_result.get("answer") not in {None, ""} and float(tool_result.get("confidence") or 0.9) >= 0.85
    if max_pattern_tools <= 0:
        return _result(False, 0.0, [], "pattern discovery disabled by budget", 0)
    if tool_solved:
        return _result(False, 0.0, [], "high-confidence deterministic tool answer; skip pattern discovery", 0)
    if problem_types == {"arithmetic"}:
        return _result(False, 0.0, [], "simple arithmetic does not need pattern discovery", 0)

    pattern_types = _pattern_types(problem_types, lower)
    has_signals = bool(pattern_types)
    allowed_route = route in {None, "", "strategy_first", "tool_then_strategy", "direct_prompt"} or not adaptive_route
    if not has_signals and (classification.get("domain") != "unknown" or confidence < 0.35):
        return _result(False, 0.0, [], "no pattern signals", 0)
    if not allowed_route:
        return _result(False, 0.0, [], f"adaptive route {route} does not request pattern discovery", 0)
    need = 0.55 + 0.1 * min(3, len(pattern_types))
    if route == "tool_then_strategy":
        need += 0.1
    if classification.get("domain") == "unknown":
        need -= 0.15
    return _result(True, min(0.95, need), pattern_types or ["unknown_abstract"], "pattern signals detected", min(max_pattern_tools, 3))


def _pattern_types(problem_types: set[str], lower: str) -> list[str]:
    out = []
    if problem_types & {"sequence_sum", "sequence_term"} or re.search(r"\b(sequence|recursive|pattern|nth)\b", lower):
        out.append("sequence")
        out.append("small_cases")
    if problem_types & {"digit_divisibility", "modular_arithmetic"} or re.search(r"\b(divisible|remainder|multiple|digits?)\b", lower):
        out.append("digit_constraints" if "digit" in lower else "modular")
    if re.search(r"\b(even|odd|parity)\b", lower):
        out.append("parity")
    if problem_types & {"probability_enumeration"} or re.search(r"\b(how many|probability|cases)\b", lower):
        out.append("probability")
        out.append("small_cases")
    if re.search(r"\b(least|greatest|minimum|maximum|find all|for all|positive integer)\b", lower):
        out.append("small_cases")
    return _dedupe(out)


def _result(applicable: bool, need: float, pattern_types: list[str], reason: str, max_tools: int) -> dict[str, Any]:
    return {
        "pattern_applicable": applicable,
        "pattern_need": round(float(need), 3),
        "pattern_types": pattern_types,
        "reason": reason,
        "max_pattern_tools": max_tools,
    }


def _dedupe(items: list[str]) -> list[str]:
    seen = set()
    out = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out
