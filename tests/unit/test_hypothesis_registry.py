from __future__ import annotations

from langgraph_math_research_agent.memory.hypothesis_registry import HypothesisRegistry


def test_duplicate_refuted_and_verified_selection():
    reg = HypothesisRegistry()
    first = reg.add_or_update("Candidate answer is 4", ["a"])
    second = reg.add_or_update("candidate answer is 4", ["b"])
    assert first["hypothesis_id"] == second["hypothesis_id"]
    assert len(reg.hypotheses) == 1
    reg.mark(first["hypothesis_id"], "verified")
    assert reg.selectable()[0]["status"] == "verified"
    reg.mark(first["hypothesis_id"], "refuted", "ce")
    assert reg.selectable() == []
    assert reg.refuted_or_abandoned()[0]["counterexample_artifact_ids"] == ["ce"]
    assert HypothesisRegistry.from_json(reg.to_json()).hypotheses[0]["status"] == "refuted"
