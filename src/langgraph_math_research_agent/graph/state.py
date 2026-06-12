from __future__ import annotations

import json
from typing import Any, Literal, TypedDict

from langgraph_math_research_agent.utils.timing import utc_now_iso


NodeStatus = Literal["pending", "running", "completed", "verified", "failed", "skipped"]


class ResearchNode(TypedDict, total=False):
    node_id: str
    title: str
    objective: str
    dependencies: list[str]
    expected_artifact_type: str
    allowed_tools: list[str]
    max_llm_calls: int
    max_tool_calls: int
    status: NodeStatus
    produced_artifact_ids: list[str]
    failure_reason: str | None


class ResearchState(TypedDict, total=False):
    run_id: str
    problem_id: str
    problem: str
    target_answer: str | None
    subject: str | None
    difficulty: str | None
    mode: str
    model_name: str
    temperature: float
    seed: int | None
    messages: list[dict]
    current_node_id: str | None
    research_dag: dict
    graph_step: int
    artifacts: list[dict]
    hypotheses: list[dict]
    failed_attempts: list[dict]
    candidate_answers: list[dict]
    verifier_results: list[dict]
    cache_events: list[dict]
    tool_calls: list[dict]
    pending_tool_result: dict | None
    llm_calls: list[dict]
    selected_context_artifact_ids: list[str]
    current_prompt_summary: str | None
    problem_classification: dict
    verification_obligations: list[dict]
    strategy_orchestration_plan: dict
    selected_strategy_cards: list[dict]
    selected_strategy_ids: list[str]
    strategy_context: str | None
    strategy_events: list[dict]
    adaptive_route: dict
    enable_adaptive_strategy: bool
    selected_protocol_ids: list[str]
    selected_protocol_defs: list[dict]
    protocol_executions: list[dict]
    protocol_artifacts: list[dict]
    protocol_context: str | None
    protocol_events: list[dict]
    protocol_applicable: bool | None
    enable_strategy_protocols: bool
    pattern_artifacts: list[dict]
    failure_signatures: list[dict]
    evidence_reports: list[dict]
    pattern_events: list[dict]
    enable_pattern_discovery: bool
    pattern_applicable: bool | None
    pattern_route: dict
    selected_pattern_artifact_ids: list[str]
    pattern_context: str | None
    tool_applicable: bool | None
    strategy_applicable: bool | None
    conservative_candidate_selection: bool
    final_answer: str | None
    final_reasoning_summary: str | None
    is_correct: bool | None
    is_verified: bool | None
    finalization_reason: str | None
    verifier_blocked: bool
    metrics: dict
    budget: dict
    errors: list[dict]
    trace_events: list[dict]
    critic_feedback: dict | None
    repair_request: dict | None
    repair_scheduled: bool
    candidate_selection: dict | None
    selected_candidate_id: str | None


def make_initial_state(
    *,
    run_id: str,
    problem_id: str,
    problem: str,
    target_answer: str | None = None,
    subject: str | None = None,
    difficulty: str | None = None,
    mode: str = "full_langgraph_harness",
    model_name: str = "unknown",
    temperature: float = 0.0,
    seed: int | None = None,
    max_llm_calls: int = 8,
    max_planner_calls: int = 1,
    max_solver_calls: int | None = None,
    max_critic_calls: int = 1,
    max_repair_attempts: int = 1,
    max_tool_calls: int = 4,
    conservative_candidate_selection: bool = False,
    enable_strategy_protocols: bool = False,
    enable_adaptive_strategy: bool = False,
    enable_pattern_discovery: bool = False,
) -> ResearchState:
    if max_solver_calls is None:
        max_solver_calls = max(2, max_llm_calls - max_planner_calls - max_critic_calls)
    return ResearchState(
        run_id=run_id,
        problem_id=problem_id,
        problem=problem,
        target_answer=target_answer,
        subject=subject,
        difficulty=difficulty,
        mode=mode,
        model_name=model_name,
        temperature=temperature,
        seed=seed,
        messages=[],
        current_node_id=None,
        research_dag={"nodes": []},
        graph_step=0,
        artifacts=[],
        hypotheses=[],
        failed_attempts=[],
        candidate_answers=[],
        verifier_results=[],
        cache_events=[],
        tool_calls=[],
        pending_tool_result=None,
        llm_calls=[],
        selected_context_artifact_ids=[],
        current_prompt_summary=None,
        problem_classification={},
        verification_obligations=[],
        strategy_orchestration_plan={},
        selected_strategy_cards=[],
        selected_strategy_ids=[],
        strategy_context=None,
        strategy_events=[],
        adaptive_route={},
        enable_adaptive_strategy=enable_adaptive_strategy,
        selected_protocol_ids=[],
        selected_protocol_defs=[],
        protocol_executions=[],
        protocol_artifacts=[],
        protocol_context=None,
        protocol_events=[],
        protocol_applicable=None,
        enable_strategy_protocols=enable_strategy_protocols,
        pattern_artifacts=[],
        failure_signatures=[],
        evidence_reports=[],
        pattern_events=[],
        enable_pattern_discovery=enable_pattern_discovery,
        pattern_applicable=None,
        pattern_route={},
        selected_pattern_artifact_ids=[],
        pattern_context=None,
        tool_applicable=None,
        strategy_applicable=None,
        conservative_candidate_selection=conservative_candidate_selection,
        final_answer=None,
        final_reasoning_summary=None,
        is_correct=None,
        is_verified=None,
        finalization_reason=None,
        verifier_blocked=False,
        metrics={
            "duplicate_attempts": 0,
            "cache_hits": 0,
            "repairs": 0,
            "solver_attempt_count": 0,
            "planner_call_count": 0,
            "critic_call_count": 0,
            "verifier_failure_count": 0,
            "repair_attempted": False,
        },
        budget={
            "max_llm_calls": max_llm_calls,
            "llm_calls_used": 0,
            "max_planner_calls": max_planner_calls,
            "planner_calls_used": 0,
            "max_solver_calls": max_solver_calls,
            "solver_calls_used": 0,
            "max_critic_calls": max_critic_calls,
            "critic_calls_used": 0,
            "max_repair_attempts": max_repair_attempts,
            "repair_attempts_used": 0,
            "max_tool_calls": max_tool_calls,
            "tool_calls_used": 0,
        },
        errors=[],
        trace_events=[],
        critic_feedback=None,
        repair_request=None,
        repair_scheduled=False,
        candidate_selection=None,
        selected_candidate_id=None,
    )


def state_to_json(state: ResearchState) -> str:
    return json.dumps(state, sort_keys=True, default=str)


def trace_update(state: ResearchState, node_id: str, details: dict | None = None) -> dict:
    event = {
        "step": int(state.get("graph_step", 0)) + 1,
        "node_id": node_id,
        "timestamp": utc_now_iso(),
        "details": details or {},
    }
    return {
        "current_node_id": node_id,
        "graph_step": event["step"],
        "trace_events": [*state.get("trace_events", []), event],
    }


def merge_state(state: ResearchState, **updates: Any) -> ResearchState:
    merged = dict(state)
    merged.update(updates)
    return ResearchState(**merged)
