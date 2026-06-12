from __future__ import annotations

from typing import Any

from langgraph_math_research_agent.utils.hashing import stable_hash


def build_obligations(problem: str, classification: dict[str, Any]) -> list[dict[str, Any]]:
    obligations: list[dict[str, Any]] = []
    problem_types = set(classification.get("problem_types") or [])
    answer_type = classification.get("answer_type") or "unknown"

    def add(kind: str, description: str, confidence: float = 0.75, evidence: dict | None = None) -> None:
        obligations.append({
            "obligation_id": stable_hash(f"{kind}:{description}")[:16],
            "type": kind,
            "description": description,
            "status": "pending",
            "evidence": evidence or {},
            "confidence": confidence,
        })

    add("format", f"Candidate answer should be parseable as answer type `{answer_type}`.", 0.6)

    if "expression_simplification" in problem_types:
        add("expression_simplification", "Candidate should be symbolically equivalent to the simplified expression from the problem.", 0.85)
    if "exponential_equation" in problem_types:
        add("equation_substitution", "Candidate should satisfy the exponential equation extracted from the problem.", 0.85)
    if "digit_divisibility" in problem_types:
        add("digit_constraint", "Candidate should use only the allowed digit alphabet.", 0.9)
        add("divisibility", "Candidate should be divisible by the required modulus.", 0.9)
        add("minimality", "Candidate should be the least positive integer satisfying the digit and divisibility constraints.", 0.85)
    if "divisor_sum" in problem_types:
        add("divisor_sum", "Candidate should equal the requested proper-divisor-sum composition.", 0.85)
    if "asy_graph_ratio" in problem_types:
        add("graph_ratio", "Candidate label should maximize the ratio encoded by graph point coordinates.", 0.85)
    if "line_angle" in problem_types:
        add("angle_dot_product", "Candidate angle should match the dot-product angle between parsed line direction vectors.", 0.85)
    if "roots_of_unity" in problem_types:
        add("roots_of_unity_order", "Candidate should be the minimal order for the parsed roots of unity condition.", 0.85)
    if "complex_magnitude" in problem_types:
        add("complex_magnitude", "Candidate should match the magnitude of the parsed complex expression.", 0.85)
    if "polynomial_degree" in problem_types:
        add("polynomial_degree", "Candidate should match the degree of the quotient polynomial implied by the identity.", 0.85)
    if "rational_asymptote_sum" in problem_types:
        add("asymptote_sum", "Candidate should equal vertical-asymptote sum plus horizontal asymptote value.", 0.8)
    if "vector_projection" in problem_types:
        add("vector_projection", "Candidate should satisfy the parsed vector projection equation.", 0.8)
    if "trig_identity" in problem_types:
        add("trig_identity", "Candidate should follow from the parsed sine/cosine/tangent relation.", 0.8)
    if "regular_polygon_rotation" in problem_types:
        add("regular_polygon_rotation", "Candidate angle should be the minimum rotation symmetry angle.", 0.8)
    if "function_evaluation" in problem_types:
        add("function_evaluation", "Candidate should equal the requested parsed function evaluation.", 0.75)

    return obligations


def obligation_status_counts(obligations: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for obligation in obligations:
        status = str(obligation.get("status") or "unknown")
        counts[status] = counts.get(status, 0) + 1
    return counts


def obligation_pass_rate(obligations: list[dict[str, Any]]) -> float | None:
    checked = [o for o in obligations if o.get("status") in {"passed", "failed"}]
    if not checked:
        return None
    return sum(1 for o in checked if o.get("status") == "passed") / len(checked)
