from __future__ import annotations

from typing import Any

from langgraph_math_research_agent.memory.pattern_artifacts import PatternArtifact
from langgraph_math_research_agent.patterns.tables import difference_table


def small_case_generator(problem: str, classification: dict[str, Any], *, max_cases: int = 8, problem_id: str | None = None) -> list[dict[str, Any]]:
    lower = (problem or "").lower()
    problem_types = set(classification.get("problem_types") or [])
    artifacts: list[dict[str, Any]] = []
    if _looks_like_alternating_sum(lower):
        cases = []
        values = []
        total = 0
        for n in range(1, max_cases + 1):
            total += n if n % 2 else -n
            cases.append({"n": n, "value": total})
            values.append(total)
        artifacts.append(PatternArtifact.create(
            kind="SmallCaseTable",
            source_tool="small_case_generator",
            problem_id=problem_id,
            inputs={"max_cases": max_cases, "pattern": "alternating_sum"},
            data={"cases": cases},
            conjecture="alternating sum pairs consecutive terms",
            support_cases=cases,
            holdout_checks=[{"case": "pair grouping", "status": "plausible"}],
            confidence=0.7,
            proof_obligations=["prove pair grouping for the requested endpoint"],
        ).to_dict())
        artifacts.append(difference_table(values, problem_id=problem_id))
        return artifacts

    if "sequence" in lower or "recursive" in lower or problem_types & {"sequence_sum", "sequence_term"}:
        cases = [{"n": n, "note": "parameter placeholder"} for n in range(1, min(max_cases, 6) + 1)]
        return [PatternArtifact.create(
            kind="SmallCaseTable",
            source_tool="small_case_generator",
            problem_id=problem_id,
            inputs={"max_cases": max_cases},
            data={"cases": cases, "status": "parameter_detected_no_formula"},
            conjecture="try evaluating small n before generalizing",
            support_cases=cases,
            confidence=0.25,
            proof_obligations=["derive actual values for small cases from the problem statement"],
        ).to_dict()]

    if "digits" in lower and ("divisible" in lower or "multiple" in lower):
        cases = [{"length": length, "note": "enumerate allowed digit strings if divisor is known"} for length in range(1, min(max_cases, 5) + 1)]
        return [PatternArtifact.create(
            kind="SmallCaseTable",
            source_tool="small_case_generator",
            problem_id=problem_id,
            inputs={"max_cases": max_cases},
            data={"cases": cases, "status": "digit_constraint_skeleton"},
            conjecture="digit constraints should be checked by length and divisibility",
            support_cases=cases,
            confidence=0.3,
            proof_obligations=["verify divisibility and minimality over allowed digit strings"],
        ).to_dict()]

    return [PatternArtifact.failure("small_case_generator", "not_applicable", problem_id=problem_id, inputs={"problem_type": list(problem_types)}).to_dict()]


def _looks_like_alternating_sum(lower: str) -> bool:
    return ("1-2+3-4" in lower.replace(" ", "")) or ("alternating" in lower and "sum" in lower)
