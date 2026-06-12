from __future__ import annotations

from langgraph_math_research_agent.verification.answer_extractor import normalize_answer
from langgraph_math_research_agent.verification.equivalence import equivalent_with_details
from langgraph_math_research_agent.verification.numeric_verifier import numeric_equivalent
from langgraph_math_research_agent.verification.symbolic_verifier import symbolic_equivalent


def score_prediction(predicted: str | None, target: str | None) -> dict:
    pred = normalize_answer(predicted)
    tgt = normalize_answer(target)
    exact = pred == tgt and pred != ""
    numeric = numeric_equivalent(pred, tgt)
    symbolic = symbolic_equivalent(pred, tgt)
    equivalence = equivalent_with_details(predicted, target)
    return {
        "prediction": pred,
        "target": tgt,
        "exact": exact,
        "numeric": numeric,
        "symbolic": symbolic,
        "equivalence_method": equivalence.method,
        "canonical_prediction": equivalence.canonical_prediction,
        "canonical_target": equivalence.canonical_target,
        "is_correct": bool(equivalence.equivalent),
    }
