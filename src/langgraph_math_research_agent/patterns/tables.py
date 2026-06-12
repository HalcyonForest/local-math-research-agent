from __future__ import annotations

from fractions import Fraction
from typing import Any

from langgraph_math_research_agent.memory.pattern_artifacts import PatternArtifact


def difference_table(sequence: list[int | Fraction | str], *, problem_id: str | None = None) -> dict[str, Any]:
    try:
        current = [Fraction(x) for x in sequence]
    except Exception:
        return PatternArtifact.failure("difference_table", "sequence_parse_failed", problem_id=problem_id, inputs={"sequence": sequence}).to_dict()
    if len(current) < 3:
        return PatternArtifact.failure("difference_table", "too_few_terms", problem_id=problem_id, inputs={"sequence": sequence}).to_dict()
    rows = [[_json_number(x) for x in current]]
    degree = None
    for level in range(1, min(5, len(current))):
        current = [current[i + 1] - current[i] for i in range(len(current) - 1)]
        rows.append([_json_number(x) for x in current])
        if current and len(set(current)) == 1:
            degree = level
            break
    conjecture = f"finite differences stabilize at degree {degree}" if degree is not None else None
    return PatternArtifact.create(
        kind="DifferenceTable",
        source_tool="difference_table",
        problem_id=problem_id,
        inputs={"sequence": [_json_number(Fraction(x)) for x in sequence]},
        data={"rows": rows, "possible_polynomial_degree": degree},
        conjecture=conjecture,
        confidence=0.55 if degree is not None else 0.25,
        proof_obligations=["justify finite-difference pattern beyond sampled cases"] if degree is not None else [],
    ).to_dict()


def _json_number(value: Fraction) -> int | str:
    if value.denominator == 1:
        return int(value.numerator)
    return f"{value.numerator}/{value.denominator}"
