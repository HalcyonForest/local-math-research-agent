from __future__ import annotations

import json

from langgraph_math_research_agent.config import HarnessConfig
from langgraph_math_research_agent.graph.build_graph import build_graph
from langgraph_math_research_agent.graph.state import make_initial_state
from langgraph_math_research_agent.models.fake import FakeModelAdapter, default_plan


def test_repair_loop_wrong_then_correct_standalone():
    responses = [
        json.dumps(default_plan()),
        "Reasoning: mistake.\nFinal answer: 5",
        "Reasoning: repaired.\nFinal answer: 4",
    ]
    model = FakeModelAdapter(responses=responses)
    graph = build_graph(model, HarnessConfig(max_critic_calls_per_problem=0))
    state = make_initial_state(
        run_id="r",
        problem_id="p",
        problem="Compute 2 + 2.",
        target_answer="4",
        max_llm_calls=6,
        max_solver_calls=2,
        max_critic_calls=0,
        max_repair_attempts=1,
    )
    final = graph.invoke(state, config={"recursion_limit": 40})
    assert final["final_answer"] == "4"
    assert final["is_correct"] is None
    assert final["is_verified"] is False
    assert final["metrics"]["repairs"] >= 1
    assert final["metrics"]["critic_call_count"] == 0
    assert final["metrics"]["repair_source"] in {"llm_only", "format_only", "tool_guided", "canonicalization"}
    assert final["repair_request"]["failed_answer"] == "5"


def test_second_wrong_answer_exhausts_repair_budget_cleanly():
    responses = [
        json.dumps(default_plan()),
        "Reasoning: mistake.\nFinal answer: 5",
        "Reasoning: still wrong.\nFinal answer: 6",
        json.dumps({
            "failure_mode": "wrong_numeric_result",
            "explanation": "still bad",
            "recommended_action": "request_new_candidate",
            "target_node_id": "generate_candidate_approaches",
            "required_context_artifact_ids": [],
            "new_constraints_for_solver": "fix arithmetic",
        }),
    ]
    model = FakeModelAdapter(responses=responses)
    graph = build_graph(model, HarnessConfig())
    state = make_initial_state(run_id="r", problem_id="p", problem="Compute 2 + 2.", target_answer="4", max_llm_calls=4)
    final = graph.invoke(state, config={"recursion_limit": 50})
    assert final["final_answer"] == "6"
    assert final["is_verified"] is False
    assert final["verifier_blocked"] is True
    assert final["finalization_reason"] == "budget_exhausted"
    assert final["metrics"]["solver_attempt_count"] == 2
    assert final["metrics"]["critic_call_count"] == 1


def test_fast_direct_repair_mode_does_not_call_critic():
    responses = [
        json.dumps(default_plan()),
        "Reasoning: mistake.\nFinal answer: 5",
        "Reasoning: still wrong.\nFinal answer: 6",
    ]
    model = FakeModelAdapter(responses=responses)
    cfg = HarnessConfig(max_critic_calls_per_problem=0, max_repair_attempts_per_problem=1)
    graph = build_graph(model, cfg)
    state = make_initial_state(
        run_id="r",
        problem_id="p",
        problem="Compute 2 + 2.",
        target_answer="4",
        max_llm_calls=3,
        max_solver_calls=2,
        max_critic_calls=0,
        max_repair_attempts=1,
    )
    final = graph.invoke(state, config={"recursion_limit": 50})
    assert final["metrics"]["solver_attempt_count"] == 2
    assert final["metrics"]["critic_call_count"] == 0
    assert final["finalization_reason"] == "budget_exhausted"


def test_selector_keeps_first_text_answer_when_repair_is_unsupported():
    responses = [
        json.dumps(default_plan()),
        "Reasoning: choose a label.\nFinal answer: Evelyn",
        "Reasoning: changed my mind.\nFinal answer: Angela",
    ]
    model = FakeModelAdapter(responses=responses)
    cfg = HarnessConfig(enable_deterministic_tools=False, max_critic_calls_per_problem=0, max_repair_attempts_per_problem=1)
    graph = build_graph(model, cfg)
    state = make_initial_state(
        run_id="r",
        problem_id="p",
        problem="Which student has the greatest average speed?",
        max_solver_calls=2,
        max_critic_calls=0,
        max_repair_attempts=1,
        max_tool_calls=0,
    )
    final = graph.invoke(state, config={"recursion_limit": 50})
    assert final["final_answer"] == "Evelyn"
    assert final["candidate_selection"]["selection_basis"] == "first_candidate_default"
    assert final["selected_candidate_id"] == final["candidate_answers"][0]["candidate_id"]


def test_selector_picks_deterministic_tool_candidate_in_graph():
    responses = [
        json.dumps(default_plan()),
        "Reasoning: mistake.\nFinal answer: 2",
    ]
    model = FakeModelAdapter(responses=responses)
    cfg = HarnessConfig(max_critic_calls_per_problem=0, max_repair_attempts_per_problem=1)
    graph = build_graph(model, cfg)
    state = make_initial_state(
        run_id="r",
        problem_id="p",
        problem="If $2^8=4^x$, what is the value of $x$?",
        max_solver_calls=2,
        max_critic_calls=0,
        max_repair_attempts=1,
        max_tool_calls=2,
    )
    final = graph.invoke(state, config={"recursion_limit": 50})
    assert final["final_answer"] == "4"
    assert final["candidate_selection"]["selection_basis"] == "deterministic_tool"
    assert final["is_verified"] is True


def test_checker_verified_repair_is_selected_in_graph():
    responses = [
        json.dumps(default_plan()),
        "Reasoning: combined incorrectly.\nFinal answer: k+2",
        "Reasoning: recomputed like terms.\nFinal answer: 2k+2",
    ]
    model = FakeModelAdapter(responses=responses)
    cfg = HarnessConfig(enable_deterministic_tools=False, max_critic_calls_per_problem=0, max_repair_attempts_per_problem=1)
    graph = build_graph(model, cfg)
    state = make_initial_state(
        run_id="r",
        problem_id="simplify",
        problem="Simplify $(-k + 4) + (-2 + 3k)$.",
        max_solver_calls=2,
        max_critic_calls=0,
        max_repair_attempts=1,
        max_tool_calls=0,
    )
    final = graph.invoke(state, config={"recursion_limit": 50})
    assert final["final_answer"] == "2k+2"
    assert final["is_verified"] is True
    assert final["candidate_selection"]["selection_basis"] == "evidence_score"
    assert final["candidate_answers"][-1]["runtime_verified_by"] == ["expression_simplification"]


def test_checker_verified_first_candidate_needs_no_repair():
    responses = [
        json.dumps(default_plan()),
        "Reasoning: tan is sin divided by cos.\nFinal answer: 2",
        "Reasoning: this response should not be used.\nFinal answer: 1",
    ]
    model = FakeModelAdapter(responses=responses)
    cfg = HarnessConfig(enable_deterministic_tools=False, max_critic_calls_per_problem=0, max_repair_attempts_per_problem=1)
    graph = build_graph(model, cfg)
    state = make_initial_state(
        run_id="r",
        problem_id="trig",
        problem=r"In right triangle $ABC$ with $\angle B = 90^\circ$, we have $\sin A = 2\cos A$. What is $\tan A$?",
        max_solver_calls=2,
        max_critic_calls=0,
        max_repair_attempts=1,
        max_tool_calls=0,
    )
    final = graph.invoke(state, config={"recursion_limit": 50})
    assert final["final_answer"] == "2"
    assert final["metrics"]["solver_attempt_count"] == 1
    assert final["is_verified"] is True
    assert final["candidate_selection"]["selection_basis"] == "evidence_score"
