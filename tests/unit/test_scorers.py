from __future__ import annotations

from langgraph_math_research_agent.evaluation.scorers import score_prediction


def test_score_exact_numeric_symbolic():
    assert score_prediction("4", "4")["is_correct"]
    assert score_prediction("0.5", "1/2")["is_correct"]
    assert score_prediction("x+x", "2*x")["is_correct"]


def test_score_latex_sqrt_and_math_delimiters():
    assert score_prediction("3*sqrt(13)", "3\\sqrt{13}")["is_correct"]
    assert score_prediction("\\( (3, \\frac{\\pi}{2}) \\)", "\\left( 3, \\frac{\\pi}{2} \\right)")["is_correct"]
    assert score_prediction("x=5", "5")["is_correct"]
