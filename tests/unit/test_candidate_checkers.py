from __future__ import annotations

import json

from langgraph_math_research_agent.graph.problem_classifier import classify_problem
from langgraph_math_research_agent.verification.candidate_checkers import check_candidate_against_obligations
from langgraph_math_research_agent.verification.obligations import build_obligations


def test_exponential_equation_passes_and_fails():
    assert _check("If $2^8 = 4^x$, find $x$.", "4")["status"] == "passed"
    assert _check("If $2^8 = 4^x$, find $x$.", "2")["status"] == "failed"


def test_digit_divisibility_and_minimality():
    passed = _check("What is the least positive integer multiple of 30 that can be written with only the digits 0 and 2?", "2220")
    failed = _check("What is the least positive integer multiple of 30 that can be written with only the digits 0 and 2?", "600")
    assert passed["status"] == "passed"
    assert set(passed["runtime_verified_by"]) == {"digit_constraint", "divisibility", "minimality"}
    assert failed["status"] == "failed"
    assert "minimality" in failed["failed_obligations"]


def test_expression_simplification_checker():
    assert _check("Simplify $(-k + 4) + (-2 + 3k)$.", "2k+2")["status"] == "passed"
    assert _check("Simplify $(-k + 4) + (-2 + 3k)$.", "k+2")["status"] == "failed"


def test_divisor_sum_checker():
    problem = "The proper divisors of 12 are 1, 2, 3, 4 and 6. What is the sum of the proper divisors of the sum of the proper divisors of 284?"
    assert _check(problem, "284")["status"] == "passed"


def test_asy_graph_ratio_checker():
    problem = 'Who has the greatest average speed? [asy] dot((2,6)); label("$Evelyn$",(2,6)); dot((3,3)); label("$Angela$",(3,3)); [/asy]'
    assert _check(problem, "Evelyn")["status"] == "passed"
    assert _check(problem, "Angela")["status"] == "failed"


def test_line_angle_checker():
    problem = r"What is the angle between these lines? \[x=y=z\]is a line. \[x=-2y=-2z\]is another line."
    assert _check(problem, "90")["status"] == "passed"
    assert _check(problem, "45")["status"] == "failed"


def test_roots_of_unity_checker():
    problem = "The roots of $z^2-z+1=0$ are roots of unity. Find the least positive integer n such that all roots satisfy z^n=1."
    assert _check(problem, "6")["status"] == "passed"
    assert _check(problem, "3")["status"] == "failed"


def test_complex_magnitude_checker():
    assert _check("Evaluate $|(1-i)^8|$.", "16")["status"] == "passed"


def test_checker_output_contains_no_target_fields():
    result = _check("If $2^8 = 4^x$, find $x$.", "4")
    payload = json.dumps(result, default=str)
    assert "target_answer" not in payload
    assert "canonical_target" not in payload
    assert "normalized_target" not in payload


def _check(problem: str, answer: str) -> dict:
    classification = classify_problem(problem)
    obligations = build_obligations(problem, classification)
    return check_candidate_against_obligations(
        problem,
        {"candidate_id": "cand", "answer": answer, "text": f"Final answer: {answer}"},
        obligations,
        classification,
    )
