from __future__ import annotations

from langgraph_math_research_agent.graph.nodes import GraphRuntime
from langgraph_math_research_agent.graph.repair_policy import repair_context
from langgraph_math_research_agent.graph.state import make_initial_state
from langgraph_math_research_agent.memory.artifact_store import ArtifactStore
from langgraph_math_research_agent.memory.hypothesis_registry import HypothesisRegistry
from langgraph_math_research_agent.models.fake import FakeModelAdapter


def test_context_includes_required_fields_and_bounds():
    state = make_initial_state(run_id="r", problem_id="p", problem="Compute 2+2")
    store = ArtifactStore()
    art = store.add_artifact("Lemma", "2+2=4", status="verified")
    reg = HypothesisRegistry()
    hyp = reg.add_or_update("wrong path")
    reg.mark(hyp["hypothesis_id"], "refuted")
    state["artifacts"] = store.artifacts
    state["hypotheses"] = reg.hypotheses
    update = GraphRuntime(FakeModelAdapter()).context_builder_node(state)
    ctx = update["current_prompt_summary"]
    assert "Problem: Compute 2+2" in ctx
    assert art["artifact_id"] in update["selected_context_artifact_ids"]
    assert "Do not repeat refuted" in ctx
    assert len(ctx) <= 1200


def test_first_pass_context_omits_empty_memory_sections():
    state = make_initial_state(run_id="r", problem_id="p", problem="Compute 2+2")
    update = GraphRuntime(FakeModelAdapter()).context_builder_node(state)
    ctx = update["current_prompt_summary"]
    assert "Problem: Compute 2+2" in ctx
    assert "Verified artifacts: []" not in ctx
    assert "Verifier feedback" not in ctx
    assert "Budget:" not in ctx


def test_repair_context_includes_failed_answer_and_verifier_feedback():
    state = make_initial_state(run_id="r", problem_id="p", problem="Compute 2+2")
    state["failed_attempts"] = [{"candidate": {"answer": "5"}}]
    state["verifier_results"] = [{"verifier_type": "numeric_or_symbolic", "status": "failed", "details": {"target": "4", "reason": "failed"}}]
    update = GraphRuntime(FakeModelAdapter()).context_builder_node(state)
    ctx = update["current_prompt_summary"]
    assert "Recent failed attempts" in ctx
    assert "Verifier feedback to repair" in ctx
    assert "target" not in ctx
    assert "4" not in ctx


def test_repair_context_unverified_answer_is_not_called_wrong_or_rejected():
    request = {
        "repair_type": "recompute_arithmetic",
        "failed_answer": "5",
        "verifier_failure_mode": "no_non_oracle_verifier_pass",
        "forbidden_answers": ["5"],
        "output_contract": "Return exactly one line: Final answer: <answer>.",
    }
    ctx = repair_context("Compute 2+2", request, [{"details": {"target": "4", "reason": "no_non_oracle_verifier_pass"}}])
    assert "could not be independently verified" in ctx
    assert "wrong" not in ctx.lower()
    assert "rejected" not in ctx.lower()
    assert "target" not in ctx
    assert "4" not in ctx


def test_repair_context_format_failure_names_format():
    request = {
        "repair_type": "format_only",
        "failed_answer": None,
        "verifier_failure_mode": "format",
        "forbidden_answers": [],
        "output_contract": "Return exactly one line: Final answer: <answer>.",
    }
    ctx = repair_context("Compute 2+2", request, [])
    assert "failed the required answer format" in ctx
