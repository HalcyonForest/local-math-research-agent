from __future__ import annotations

from langgraph_math_research_agent.verification.answer_extractor import extract_answer, normalize_answer
from langgraph_math_research_agent.verification.counterexample_search import find_simple_counterexample
from langgraph_math_research_agent.verification.equivalence import equivalent_with_details
from langgraph_math_research_agent.verification.format_verifier import verify_answer_format
from langgraph_math_research_agent.verification.numeric_verifier import numeric_equivalent
from langgraph_math_research_agent.verification.symbolic_verifier import symbolic_equivalent
from langgraph_math_research_agent.verification.verifier_gates import final_gate_passed, runtime_gate_passed, verify_candidate, verify_candidate_runtime


def test_answer_extractor_and_normalization():
    assert extract_answer(r"work \boxed{4}") == "4"
    assert extract_answer(r"work \boxed{\frac{3}{2}}") == "(3)/(2)"
    assert extract_answer("Final answer: 1/2.") == "1/2"
    assert extract_answer("Therefore the answer is 0.75.") == "0.75"
    assert extract_answer("Thus, x = 42.") == "42"
    assert normalize_answer(r"\frac{1}{2}") == "(1)/(2)"


def test_numeric_symbolic_and_final_gate():
    assert numeric_equivalent("0.5", "1/2")
    assert symbolic_equivalent("x+x", "2*x")
    results = verify_candidate("Final answer: 4", "4", "a")
    assert final_gate_passed(results)
    assert verify_answer_format("no final")["status"] == "failed"


def test_runtime_verifier_is_target_free_and_requires_non_oracle_gate():
    results = verify_candidate_runtime("Final answer: 999999", trusted_tool=False)
    assert not runtime_gate_passed(results)
    assert results[-1]["details"]["reason"] == "no_non_oracle_verifier_pass"
    assert all("target" not in (r.get("details") or {}) for r in results if isinstance(r.get("details"), dict))

    tool_results = verify_candidate_runtime("Final answer: 4", trusted_tool=True)
    assert runtime_gate_passed(tool_results)
    assert tool_results[-1]["details"]["reason"] == "trusted_deterministic_tool"


def test_verifier_canonical_equivalences():
    cases = [
        ("Final answer: (3, pi/2)", r"\left(3,\frac{\pi}{2}\right)"),
        ("Final answer: x = 5", "5"),
        ("Final answer: 42 inches", "42"),
        ("Final answer: 90^\\circ", "90"),
        ("Final answer: 90°", r"90^\circ"),
        ("Final answer: Evelyn.", r"\text{Evelyn}"),
        ("Final answer: 3sqrt(3)/4", r"\frac{3\sqrt{3}}{4}"),
        ("Final answer: 6-5i", "6 - 5i"),
        ("Final answer: {3,2,1}", "{1,2,3}"),
    ]
    for candidate, target in cases:
        results = verify_candidate(candidate, target)
        assert final_gate_passed(results), (candidate, target, results)
        assert results[-1]["details"]["equivalence_method"] != "none"


def test_counterexample_search_refutes_false_claim():
    result = find_simple_counterexample("x >= x^2")
    assert result["status"] == "failed"


def test_malformed_list_call_does_not_emit_syntax_warning():
    result = equivalent_with_details("[1, 2](3)", "3")
    assert result.equivalent is False
