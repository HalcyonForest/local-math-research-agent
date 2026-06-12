from __future__ import annotations

import re
from typing import Any

from langgraph_math_research_agent.memory.pattern_artifacts import PatternArtifact


DEFAULT_MODULI = [2, 3, 4, 5, 7, 8, 9, 11]


def modular_pattern_scanner(
    problem: str,
    classification: dict[str, Any],
    *,
    moduli: list[int] | None = None,
    problem_id: str | None = None,
) -> dict[str, Any]:
    lower = (problem or "").lower()
    problem_types = set(classification.get("problem_types") or [])
    if not (problem_types & {"digit_divisibility", "modular_arithmetic"} or any(t in lower for t in ["divisible", "remainder", "multiple", "digits"])):
        return PatternArtifact.failure("modular_pattern_scanner", "not_applicable", problem_id=problem_id).to_dict()
    moduli = moduli or DEFAULT_MODULI
    divisor = _extract_divisor(lower)
    observations = []
    if divisor:
        for modulus in moduli:
            observations.append({
                "modulus": modulus,
                "divisor_residue": divisor % modulus,
                "useful": divisor % modulus == 0 or modulus in {2, 3, 5, 9, 10},
            })
    digit_set = _extract_digit_set(lower)
    data = {"divisor": divisor, "digit_set": sorted(digit_set) if digit_set else None, "observations": observations}
    conjecture = None
    obligations = []
    confidence = 0.35
    if divisor and digit_set:
        conjecture = f"candidate must use only digits {sorted(digit_set)} and be divisible by {divisor}"
        obligations = ["check digit set", f"check divisibility by {divisor}", "check minimality if problem asks least/greatest"]
        confidence = 0.65
    elif divisor:
        conjecture = f"candidate must satisfy divisibility by {divisor}"
        obligations = [f"check divisibility by {divisor}"]
        confidence = 0.5
    return PatternArtifact.create(
        kind="ModularPattern",
        source_tool="modular_pattern_scanner",
        problem_id=problem_id,
        inputs={"moduli": moduli},
        data=data,
        conjecture=conjecture,
        confidence=confidence,
        proof_obligations=obligations,
    ).to_dict()


def parity_pattern_scanner(problem: str, classification: dict[str, Any], *, problem_id: str | None = None) -> dict[str, Any]:
    lower = (problem or "").lower()
    signals = set((classification.get("features") or {}).get("signals") or [])
    if not ("parity" in signals or re.search(r"\b(even|odd|parity)\b", lower)):
        return PatternArtifact.failure("parity_pattern_scanner", "not_applicable", problem_id=problem_id).to_dict()
    return PatternArtifact.create(
        kind="ParityPattern",
        source_tool="parity_pattern_scanner",
        problem_id=problem_id,
        data={"signals": sorted(signals | {"parity"})},
        conjecture="parity should be preserved or split into even/odd cases",
        confidence=0.45,
        proof_obligations=["check both parity classes or prove parity invariant"],
    ).to_dict()


def _extract_divisor(lower: str) -> int | None:
    for pattern in [r"multiple of\s+(\d+)", r"divisible by\s+(\d+)", r"remainder when divided by\s+(\d+)"]:
        match = re.search(pattern, lower)
        if match:
            return int(match.group(1))
    return None


def _extract_digit_set(lower: str) -> set[int] | None:
    if "digits" not in lower:
        return None
    match = re.search(r"digits?\s+(?:are|is|from|using|only)?\s*([0-9,\sand]+)", lower)
    if not match:
        return None
    digits = {int(ch) for ch in match.group(1) if ch.isdigit()}
    return digits or None
