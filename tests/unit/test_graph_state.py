from __future__ import annotations

from langgraph_math_research_agent.graph.checkpoints import load_checkpoint, save_checkpoint
from langgraph_math_research_agent.graph.state import make_initial_state, state_to_json, trace_update
from langgraph_math_research_agent.utils.budget import increment_budget


def test_state_initializes_and_serializes(tmp_path):
    state = make_initial_state(run_id="r", problem_id="p", problem="2+2", target_answer="4")
    assert state["problem"] == "2+2"
    assert "artifacts" in state
    assert state["pattern_artifacts"] == []
    assert state["failure_signatures"] == []
    assert state["evidence_reports"] == []
    assert "2+2" in state_to_json(state)
    path = tmp_path / "checkpoint.json"
    save_checkpoint(state, path)
    loaded = load_checkpoint(path)
    assert loaded["problem_id"] == "p"


def test_node_update_does_not_erase_fields():
    state = make_initial_state(run_id="r", problem_id="p", problem="2+2")
    update = trace_update(state, "node")
    merged = {**state, **update}
    assert merged["problem"] == "2+2"
    assert merged["current_node_id"] == "node"


def test_budget_updates():
    state = make_initial_state(run_id="r", problem_id="p", problem="2+2")
    budget = increment_budget(state["budget"], "llm_calls")
    assert budget["llm_calls_used"] == 1
