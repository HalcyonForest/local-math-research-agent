from __future__ import annotations

from langgraph_math_research_agent.graph.pattern_context import build_pattern_context


def test_pattern_context_is_bounded_and_target_free():
    artifact = {
        "artifact_id": "pat",
        "kind": "SmallCaseTable",
        "source_tool": "small_case_generator",
        "conjecture": "pair terms",
        "support_cases": [{"n": 1}, {"n": 2}],
        "holdout_checks": [{"status": "plausible"}],
        "proof_obligations": ["prove pairing"],
    }
    context = build_pattern_context([artifact], max_chars=300)
    assert len(context) <= 300
    assert "Use these as hypotheses" in context
    assert "target" not in context.lower()


def test_empty_pattern_context_is_quiet():
    assert build_pattern_context([]) == ""


def test_rejected_useless_artifact_omitted():
    context = build_pattern_context([{"kind": "PatternFailure", "rejected": True, "rejection_reason": "no"}])
    assert context == ""
