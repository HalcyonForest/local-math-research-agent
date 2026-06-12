from __future__ import annotations

def route_after_tool_router(state: dict) -> str:
    return "tool_executor_node" if state.get("metrics", {}).get("tool_requested") else "artifact_writer_node"


def direct_repair_available(state: dict) -> bool:
    budget = state.get("budget", {})
    return (
        int(budget.get("repair_attempts_used", 0)) < int(budget.get("max_repair_attempts", 0))
        and int(budget.get("solver_calls_used", 0)) < int(budget.get("max_solver_calls", 0))
    )


def critic_available(state: dict) -> bool:
    budget = state.get("budget", {})
    return int(budget.get("critic_calls_used", 0)) < int(budget.get("max_critic_calls", 0))


def route_after_verifier(state: dict) -> str:
    if state.get("is_verified") is True:
        return "finalizer_node"
    if direct_repair_available(state):
        return "repair_router_node"
    if critic_available(state):
        return "critic_node"
    return "finalizer_node"


def route_after_repair(state: dict) -> str:
    if state.get("is_verified") is True:
        return "finalizer_node"
    critic = state.get("critic_feedback") or {}
    if critic.get("recommended_action") in {"stop_due_to_budget", "finalize_with_warning"}:
        return "finalizer_node"
    if state.get("repair_scheduled"):
        return "context_builder_node"
    if direct_repair_available(state):
        return "context_builder_node"
    return "finalizer_node"
