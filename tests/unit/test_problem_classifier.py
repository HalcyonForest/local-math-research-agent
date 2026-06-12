from __future__ import annotations

from langgraph_math_research_agent.graph.problem_classifier import classify_problem


def test_classifies_exponential_equation():
    result = classify_problem("If $2^8 = 4^x$, find $x$.")
    assert result["domain"] == "algebra"
    assert "exponential_equation" in result["problem_types"]


def test_classifies_digit_divisibility():
    result = classify_problem("What is the least positive integer multiple of 30 that can be written with only the digits 0 and 2?")
    assert result["domain"] == "number_theory"
    assert "digit_divisibility" in result["problem_types"]
    assert result["answer_type"] == "integer"


def test_classifies_asy_average_speed_graph():
    problem = 'Which runner has greatest average speed? [asy] dot((2,6)); label("$Evelyn$",(2,6)); [/asy]'
    result = classify_problem("Find the greatest average speed. " + problem)
    assert result["domain"] == "text_graph"
    assert "asy_graph_ratio" in result["problem_types"]


def test_classifies_line_angle():
    result = classify_problem(r"What is the angle between these lines? \[x=y=z\]is a line. \[x=-2y=-2z\]is another line.")
    assert "line_angle" in result["problem_types"]
    assert result["answer_type"] == "angle"


def test_classifies_roots_of_unity():
    result = classify_problem("The roots of $z^2-z+1=0$ are roots of unity. Find the least positive n.")
    assert "roots_of_unity" in result["problem_types"]


def test_unknown_classification_is_clean():
    result = classify_problem("This is not a parseable math problem.")
    assert result["domain"] == "unknown"
    assert result["problem_types"] == ["unknown"]
