from __future__ import annotations

import json

from langgraph_math_research_agent.graph.problem_classifier import classify_problem
from langgraph_math_research_agent.verification.obligations import build_obligations


def _types(problem: str) -> set[str]:
    classification = classify_problem(problem)
    obligations = build_obligations(problem, classification)
    json.dumps(obligations)
    return {obligation["type"] for obligation in obligations}


def test_builds_exponential_obligation():
    assert "equation_substitution" in _types("If $2^8 = 4^x$, find $x$.")


def test_builds_digit_obligations():
    types = _types("What is the least positive integer multiple of 30 that can be written with only the digits 0 and 2?")
    assert {"digit_constraint", "divisibility", "minimality"} <= types


def test_builds_graph_and_angle_obligations():
    assert "graph_ratio" in _types('Find greatest average speed. [asy] dot((2,6)); label("$Evelyn$",(2,6)); [/asy]')
    assert "angle_dot_product" in _types(r"What is the angle between these lines? \[x=y=z\]is a line. \[x=-2y=-2z\]is another line.")


def test_unknown_has_format_only_obligation():
    types = _types("Unclassified prompt.")
    assert types == {"format"}
