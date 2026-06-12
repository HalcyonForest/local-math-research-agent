from __future__ import annotations

from langgraph_math_research_agent.graph.routers import route_after_repair, route_after_tool_router, route_after_verifier


def test_routes():
    assert route_after_tool_router({"metrics": {"tool_requested": True}}) == "tool_executor_node"
    assert route_after_tool_router({"metrics": {"tool_requested": False}}) == "artifact_writer_node"
    assert route_after_repair({"is_verified": True, "budget": {"max_llm_calls": 1, "llm_calls_used": 0}}) == "finalizer_node"
    assert route_after_verifier({"is_verified": False, "budget": {"max_repair_attempts": 1, "repair_attempts_used": 0, "max_solver_calls": 2, "solver_calls_used": 1}}) == "repair_router_node"
    assert route_after_repair({"is_verified": False, "repair_scheduled": True, "budget": {"max_repair_attempts": 1, "repair_attempts_used": 1, "max_solver_calls": 2, "solver_calls_used": 1}}) == "context_builder_node"
    assert route_after_repair({"is_verified": False, "budget": {"max_llm_calls": 1, "llm_calls_used": 1}}) == "finalizer_node"
