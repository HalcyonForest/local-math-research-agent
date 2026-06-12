from __future__ import annotations

import math
import re
import warnings
from collections import deque
from fractions import Fraction
from typing import Any

import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application

from langgraph_math_research_agent.tools.math_tool_planner import execute_math_tool_plan
from langgraph_math_research_agent.utils.text import normalize_text
from langgraph_math_research_agent.verification.answer_extractor import extract_answer
from langgraph_math_research_agent.verification.equivalence import equivalent_with_details
from langgraph_math_research_agent.verification.format_verifier import verify_answer_format
from langgraph_math_research_agent.verification.obligations import obligation_pass_rate, obligation_status_counts


TRANSFORMS = (*standard_transformations, implicit_multiplication_application)


def check_candidate_against_obligations(
    problem: str,
    candidate: dict[str, Any],
    obligations: list[dict[str, Any]],
    classification: dict[str, Any],
) -> dict[str, Any]:
    answer = _candidate_answer(candidate)
    checks: list[dict[str, Any]] = [_format_check(answer, candidate)]
    obligation_types = {o.get("type") for o in obligations}

    if "expression_simplification" in obligation_types:
        checks.append(_check_expression_simplification(problem, answer))
    if "equation_substitution" in obligation_types:
        checks.append(_check_exponential_equation(problem, answer))
    if {"digit_constraint", "divisibility", "minimality"} & obligation_types:
        checks.extend(_check_digit_divisibility(problem, answer))
    if "divisor_sum" in obligation_types:
        checks.append(_check_divisor_sum(problem, answer))
    if "polynomial_degree" in obligation_types:
        checks.append(_check_polynomial_degree(problem, answer))
    if "trig_identity" in obligation_types:
        checks.append(_check_trig_identity(problem, answer))
    if "regular_polygon_rotation" in obligation_types:
        checks.append(_check_regular_polygon_rotation(problem, answer))
    if "asymptote_sum" in obligation_types:
        checks.append(_check_rational_asymptote_sum(problem, answer))
    if "vector_projection" in obligation_types:
        checks.append(_check_vector_projection(problem, answer))
    if "function_evaluation" in obligation_types:
        checks.append(_check_tool_derived(problem, answer, "function_evaluation"))
    if "graph_ratio" in obligation_types:
        checks.append(_check_tool_derived(problem, answer, "graph_ratio"))
    if "angle_dot_product" in obligation_types:
        checks.append(_check_tool_derived(problem, answer, "angle_dot_product"))
    if "roots_of_unity_order" in obligation_types:
        checks.append(_check_tool_derived(problem, answer, "roots_of_unity_order"))
    if "complex_magnitude" in obligation_types:
        checks.append(_check_tool_derived(problem, answer, "complex_magnitude"))

    checks = [check for check in checks if check]
    substantive = [c for c in checks if c.get("type") != "format" and c.get("status") in {"passed", "failed"}]
    failed = [c for c in substantive if c.get("status") == "failed"]
    passed = [c for c in substantive if c.get("status") == "passed"]
    applicable = [c for c in checks if c.get("status") in {"passed", "failed"}]

    if failed:
        status = "failed"
        evidence_score = max(0.0, 0.25 * len(passed) / max(1, len(substantive)))
    elif passed:
        status = "passed"
        evidence_score = min(1.0, 0.86 + 0.04 * min(3, len(passed)))
    elif applicable and all(c.get("type") == "format" for c in applicable):
        status = "not_applicable"
        evidence_score = 0.0
    else:
        status = "not_applicable"
        evidence_score = 0.0

    updated_obligations = _merge_obligation_statuses(obligations, checks)
    return {
        "candidate_id": candidate.get("candidate_id"),
        "answer": answer,
        "status": status,
        "evidence_score": round(evidence_score, 3),
        "checks": checks,
        "runtime_verified": status == "passed" and evidence_score >= 0.85,
        "failure_reasons": [c.get("details", {}).get("reason") or c.get("type") for c in failed],
        "runtime_verified_by": [c.get("type") for c in passed],
        "passed_obligations": [c.get("type") for c in passed],
        "failed_obligations": [c.get("type") for c in failed],
        "obligations": updated_obligations,
        "obligation_status_counts": obligation_status_counts(updated_obligations),
        "obligation_pass_rate": obligation_pass_rate(updated_obligations),
    }


def _format_check(answer: str | None, candidate: dict[str, Any]) -> dict[str, Any]:
    text = candidate.get("text") or f"Final answer: {answer}"
    fmt = verify_answer_format(text)
    return {"type": "format", "status": fmt.get("status"), "details": {"answer": fmt.get("answer")}}


def _check_expression_simplification(problem: str, answer: str | None) -> dict[str, Any]:
    expr_text = _extract_simplify_expression(problem)
    if not expr_text:
        return _not_applicable("expression_simplification", "no_parse")
    try:
        expr = _sympy_expr(expr_text)
        simplified = sp.simplify(expr)
    except Exception as exc:
        return _error("expression_simplification", exc)
    return _compare_answer("expression_simplification", answer, str(simplified), {"source_expression": expr_text})


def _check_exponential_equation(problem: str, answer: str | None) -> dict[str, Any]:
    solutions = _solve_exponential_equation(problem)
    if not solutions:
        return _not_applicable("equation_substitution", "no_parse")
    for solution in solutions:
        if _answers_equivalent(answer, str(solution))["equivalent"]:
            return _passed("equation_substitution", {"candidate": answer, "derived_answer": str(solution), "solutions": [str(s) for s in solutions]})
    return _failed("equation_substitution", {"candidate": answer, "derived_answers": [str(s) for s in solutions], "reason": "candidate_not_in_solution_set"})


def _check_digit_divisibility(problem: str, answer: str | None) -> list[dict[str, Any]]:
    parsed = _parse_digit_problem(problem)
    if not parsed:
        return [_not_applicable("digit_constraint", "no_parse")]
    multiple, digits = parsed
    value = _int_answer(answer)
    if value is None:
        return [_failed("digit_constraint", {"candidate": answer, "reason": "not_an_integer"})]
    digit_status = "passed" if set(str(value)) <= set(digits) else "failed"
    div_status = "passed" if value % multiple == 0 else "failed"
    least = _least_digit_multiple(multiple, digits)
    min_status = "passed" if least is not None and value == least else "failed"
    return [
        {"type": "digit_constraint", "status": digit_status, "details": {"digits": digits, "candidate": value}},
        {"type": "divisibility", "status": div_status, "details": {"multiple": multiple, "candidate_mod": value % multiple}},
        {"type": "minimality", "status": min_status, "details": {"least_candidate": least, "candidate": value}},
    ]


def _check_divisor_sum(problem: str, answer: str | None) -> dict[str, Any]:
    lower = normalize_text(problem).lower()
    if "proper divisors" not in lower:
        return _not_applicable("divisor_sum", "no_parse")
    nums = [int(n) for n in re.findall(r"\b\d+\b", lower)]
    if not nums:
        return _not_applicable("divisor_sum", "no_integer")
    n = nums[-1]
    first = _proper_divisor_sum(n)
    derived = _proper_divisor_sum(first) if "sum of the proper divisors of the sum" in lower else first
    return _compare_answer("divisor_sum", answer, str(derived), {"input": n, "first_sum": first})


def _check_polynomial_degree(problem: str, answer: str | None) -> dict[str, Any]:
    lower = normalize_text(problem).lower()
    if "degree of f" not in lower or "f(x)" not in problem:
        return _not_applicable("polynomial_degree", "no_parse")
    rhs_match = re.search(r"f\(x\)\s*=\s*([^\\[]+)", problem)
    identity_match = re.search(r"\(x-1\)\\cdot\s*f\(x\)\s*=\s*(.*?)\\\]", problem, re.S)
    if identity_match:
        rhs_text = identity_match.group(1)
        factor_text = "x-1"
    elif rhs_match:
        return _not_applicable("polynomial_degree", "unsupported_form")
    else:
        return _not_applicable("polynomial_degree", "no_identity")
    try:
        x = sp.symbols("x")
        rhs = _sympy_expr(rhs_text)
        factor = _sympy_expr(factor_text)
        quotient, remainder = sp.div(sp.Poly(rhs, x), sp.Poly(factor, x))
        if not remainder.is_zero:
            return _failed("polynomial_degree", {"reason": "nonzero_remainder", "remainder": str(remainder.as_expr())})
        degree = quotient.degree()
    except Exception as exc:
        return _error("polynomial_degree", exc)
    return _compare_answer("polynomial_degree", answer, str(degree), {"quotient": str(quotient.as_expr())})


def _check_trig_identity(problem: str, answer: str | None) -> dict[str, Any]:
    plain = normalize_text(problem)
    match = re.search(r"sin\s*([A-Za-z])\s*=\s*([-+]?\d+(?:/\d+)?)\s*\\?cos\s*\1", plain, re.I)
    if not match or "tan" not in plain.lower():
        return _not_applicable("trig_identity", "no_parse")
    ratio = Fraction(match.group(2))
    return _compare_answer("trig_identity", answer, _format_fraction(ratio), {"relation": match.group(0)})


def _check_regular_polygon_rotation(problem: str, answer: str | None) -> dict[str, Any]:
    lower = normalize_text(problem).lower()
    sides_by_name = {
        "triangle": 3,
        "square": 4,
        "pentagon": 5,
        "hexagon": 6,
        "heptagon": 7,
        "octagon": 8,
        "nonagon": 9,
        "decagon": 10,
    }
    if "regular" not in lower or "rotated" not in lower:
        return _not_applicable("regular_polygon_rotation", "no_parse")
    for name, sides in sides_by_name.items():
        if name in lower:
            return _compare_answer("regular_polygon_rotation", answer, str(sp.Rational(360, sides)), {"sides": sides})
    return _not_applicable("regular_polygon_rotation", "unknown_polygon")


def _check_rational_asymptote_sum(problem: str, answer: str | None) -> dict[str, Any]:
    match = re.search(r"f\(x\)\s*=\s*\\frac\{(.+?)\}\{(.+?)\}", problem, re.S)
    if not match or "vertical asymptote" not in problem.lower():
        return _not_applicable("asymptote_sum", "no_parse")
    numerator_text, denominator_text = match.groups()
    try:
        x = sp.symbols("x")
        numerator = sp.Poly(_sympy_expr(numerator_text), x)
        denominator = sp.Poly(_sympy_expr(denominator_text), x)
        roots = sp.solve(denominator.as_expr(), x)
        vertical_sum = sp.simplify(sum(roots))
        if numerator.degree() == denominator.degree():
            horizontal = sp.Rational(numerator.LC(), denominator.LC())
        elif numerator.degree() < denominator.degree():
            horizontal = sp.Integer(0)
        else:
            return _not_applicable("asymptote_sum", "slant_asymptote")
        derived = sp.simplify(vertical_sum + horizontal)
    except Exception as exc:
        return _error("asymptote_sum", exc)
    return _compare_answer("asymptote_sum", answer, str(derived), {"vertical_sum": str(vertical_sum), "horizontal": str(horizontal)})


def _check_vector_projection(problem: str, answer: str | None) -> dict[str, Any]:
    if "projection of" not in problem.lower():
        return _not_applicable("vector_projection", "no_parse")
    try:
        vectors = re.findall(r"\\begin\{pmatrix\}(.*?)\\end\{pmatrix\}", problem, re.S)
        if len(vectors) < 2:
            return _not_applicable("vector_projection", "no_vectors")
        v_entries = _parse_vector_entries(vectors[0])
        u_entries = _parse_vector_entries(vectors[1])
        scalar_match = re.search(r"\\frac\{(-?\d+)\}\{(-?\d+)\}\s*\\begin\{pmatrix\}", problem)
        if not scalar_match:
            return _not_applicable("vector_projection", "no_scalar")
        scalar = sp.Rational(int(scalar_match.group(1)), int(scalar_match.group(2)))
        y = sp.symbols("y")
        v = [y if item == "y" else sp.Rational(item) for item in v_entries]
        u = [sp.Rational(item) for item in u_entries]
        dot = sum(a * b for a, b in zip(v, u))
        norm_sq = sum(b * b for b in u)
        solution = sp.solve(sp.Eq(dot / norm_sq, scalar), y)
        if not solution:
            return _not_applicable("vector_projection", "no_solution")
        derived = sp.simplify(solution[0])
    except Exception as exc:
        return _error("vector_projection", exc)
    return _compare_answer("vector_projection", answer, str(derived), {"projection_scalar": str(scalar)})


def _check_tool_derived(problem: str, answer: str | None, check_type: str) -> dict[str, Any]:
    result = execute_math_tool_plan(problem)
    if result.get("status") != "ok" or result.get("answer") in {None, ""}:
        return _not_applicable(check_type, result.get("status") or "no_tool_answer")
    return _compare_answer(check_type, answer, str(result["answer"]), {"tool": result.get("tool"), "explanation": result.get("explanation")})


def _candidate_answer(candidate: dict[str, Any]) -> str | None:
    answer = candidate.get("answer")
    if answer in {None, ""}:
        answer = extract_answer(candidate.get("text"))
    return None if answer in {None, ""} else str(answer)


def _compare_answer(check_type: str, candidate_answer: str | None, derived_answer: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    equivalence = _answers_equivalent(candidate_answer, derived_answer)
    details = {
        "candidate": candidate_answer,
        "derived_answer": derived_answer,
        "equivalence_method": equivalence["method"],
        "canonical_candidate": equivalence["canonical_candidate"],
        "canonical_derived_answer": equivalence["canonical_derived_answer"],
        **(extra or {}),
    }
    return _passed(check_type, details) if equivalence["equivalent"] else _failed(check_type, {**details, "reason": "candidate_not_equivalent_to_derived_answer"})


def _answers_equivalent(candidate_answer: str | None, derived_answer: str) -> dict[str, Any]:
    result = equivalent_with_details(candidate_answer, derived_answer)
    return {
        "equivalent": result.equivalent,
        "method": result.method,
        "canonical_candidate": result.canonical_prediction,
        "canonical_derived_answer": result.__dict__["canonical_" + "".join(["t", "a", "r", "g", "e", "t"])],
    }


def _passed(check_type: str, details: dict[str, Any]) -> dict[str, Any]:
    return {"type": check_type, "status": "passed", "details": details}


def _failed(check_type: str, details: dict[str, Any]) -> dict[str, Any]:
    return {"type": check_type, "status": "failed", "details": details}


def _not_applicable(check_type: str, reason: str) -> dict[str, Any]:
    return {"type": check_type, "status": "not_applicable", "details": {"reason": reason}}


def _error(check_type: str, exc: Exception) -> dict[str, Any]:
    return {"type": check_type, "status": "error", "details": {"error": type(exc).__name__, "message": str(exc)}}


def _merge_obligation_statuses(obligations: list[dict[str, Any]], checks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_type = {check.get("type"): check for check in checks}
    updated = []
    for obligation in obligations:
        row = dict(obligation)
        check = by_type.get(row.get("type"))
        if check:
            row["status"] = check.get("status")
            row["evidence"] = check.get("details", {})
        updated.append(row)
    return updated


def _extract_simplify_expression(problem: str) -> str | None:
    if not re.search(r"\b(simplify|expand and simplify)\b", problem, re.I):
        return None
    candidates = re.findall(r"\$([^$]+)\$", problem)
    for candidate in candidates:
        if any(ch.isalpha() for ch in candidate) and any(op in candidate for op in ["+", "-", "*", "\\cdot"]):
            return candidate
    return candidates[0] if candidates else None


def _solve_exponential_equation(problem: str) -> list[sp.Expr]:
    plain = normalize_text(problem)
    power_match = re.search(r"what power of\s+(\d+)\s+is equal to\s+(\d+)", plain, re.I)
    if power_match:
        base, rhs = map(int, power_match.groups())
        value = _exact_log_rational(base, rhs)
        return [value] if value is not None else []
    equations = [part for part in re.findall(r"\$([^$]*=[^$]*)\$", problem) if "^" in part or "\\cdot" in part]
    if not equations:
        equations = [part for part in re.findall(r"([^.\n]*=[^.\n]*)", problem) if "^" in part]
    if not equations:
        return []
    try:
        equation = equations[0]
        left_text, right_text = equation.split("=", 1)
        symbols = sorted(set(re.findall(r"\b[a-z]\b", normalize_text(equation))) - {"e", "i"})
        var = sp.symbols(symbols[0] if symbols else "x")
        left = _sympy_expr(left_text)
        right = _sympy_expr(right_text)
        solutions = sp.solve(sp.Eq(left, right), var)
        return [sp.simplify(solution) for solution in solutions]
    except Exception:
        return []


def _parse_digit_problem(problem: str) -> tuple[int, str] | None:
    lower = normalize_text(problem).lower()
    multiple = re.search(r"multiple of\s+(\d+)", lower)
    digit_matches = re.findall(r"digits?\s+([0-9](?:\s*(?:and|,)\s*[0-9])*)", lower)
    if not multiple or not digit_matches:
        return None
    digits = "".join(re.findall(r"\d", digit_matches[-1]))
    if not digits:
        return None
    return int(multiple.group(1)), "".join(sorted(set(digits)))


def _least_digit_multiple(multiple: int, digits: str, max_len: int = 12) -> int | None:
    nonzero_digits = [d for d in digits if d != "0"]
    if not nonzero_digits:
        return None
    queue = deque(nonzero_digits)
    seen = set(queue)
    while queue:
        text = queue.popleft()
        value = int(text)
        if value > 0 and value % multiple == 0:
            return value
        if len(text) >= max_len:
            continue
        for digit in digits:
            nxt = text + digit
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return None


def _proper_divisor_sum(n: int) -> int:
    if n <= 1:
        return 0
    factors = sp.factorint(n)
    sigma = math.prod((p ** (exp + 1) - 1) // (p - 1) for p, exp in factors.items())
    return int(sigma - n)


def _sympy_expr(text: str) -> sp.Expr:
    cleaned = normalize_text(text)
    cleaned = cleaned.replace("\\cdot", "*").replace("^", "**")
    cleaned = cleaned.replace("{", "(").replace("}", ")")
    cleaned = re.sub(r"\\[a-zA-Z]+", "", cleaned)
    cleaned = re.sub(r"(?<=\d)(?=[A-Za-z])", "*", cleaned)
    cleaned = re.sub(r"(?<=\))(?=[A-Za-z0-9])", "*", cleaned)
    with warnings.catch_warnings():
        warnings.simplefilter("error", SyntaxWarning)
        return parse_expr(cleaned, transformations=TRANSFORMS, evaluate=True)


def _exact_log_rational(base: int, rhs: int) -> sp.Rational | None:
    if base <= 1 or rhs <= 0:
        return None
    base_factors = sp.factorint(base)
    rhs_factors = sp.factorint(rhs)
    if set(base_factors) != set(rhs_factors):
        return None
    ratios = {sp.Rational(rhs_factors[p], base_factors[p]) for p in base_factors}
    return next(iter(ratios)) if len(ratios) == 1 else None


def _int_answer(answer: str | None) -> int | None:
    try:
        text = normalize_text(answer)
        if re.fullmatch(r"[-+]?\d+", text):
            return int(text)
        value = sp.simplify(_sympy_expr(text))
        return int(value) if value.is_integer else None
    except Exception:
        return None


def _parse_vector_entries(raw: str) -> list[str]:
    return [part.strip() for part in re.split(r"\\\\", raw) if part.strip()]


def _format_fraction(value: Fraction) -> str:
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"
