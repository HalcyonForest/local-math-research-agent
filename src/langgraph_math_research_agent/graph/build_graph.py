from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from langgraph_math_research_agent.config import HarnessConfig

from .nodes import GraphRuntime
from .routers import route_after_repair, route_after_tool_router, route_after_verifier
from .state import ResearchState


def build_graph(model, cfg: HarnessConfig | None = None):
    runtime = GraphRuntime(
        model,
        enable_cache=True if cfg is None else cfg.enable_semantic_cache,
        enable_planner=True if cfg is None else cfg.enable_planner,
        enable_tools=True if cfg is None else cfg.enable_deterministic_tools,
        enable_strategy_retrieval=False if cfg is None else cfg.enable_strategy_retrieval,
        strategy_banks=None if cfg is None else cfg.strategy_banks,
        strategy_control="relevant" if cfg is None else cfg.strategy_control,
        max_strategy_cards=5 if cfg is None else cfg.max_strategy_cards,
        strategy_selection_profile="standard" if cfg is None else cfg.strategy_selection_profile,
        strategy_context_style="standard" if cfg is None else cfg.strategy_context_style,
        enable_strategy_protocols=False if cfg is None else cfg.enable_strategy_protocols,
        max_strategy_protocols=2 if cfg is None else cfg.max_strategy_protocols,
        strategy_protocol_control="relevant" if cfg is None else cfg.strategy_protocol_control,
        enable_adaptive_strategy=False if cfg is None else cfg.enable_adaptive_strategy,
        adaptive_strategy_control="relevant" if cfg is None else cfg.adaptive_strategy_control,
        enable_pattern_discovery=False if cfg is None else cfg.enable_pattern_discovery,
        max_pattern_tools=3 if cfg is None else cfg.max_pattern_tools,
        pattern_control="relevant" if cfg is None else cfg.pattern_control,
    )
    graph = StateGraph(ResearchState)
    graph.add_node("initialize_state_node", runtime.initialize_state_node)
    graph.add_node("problem_classifier_node", runtime.problem_classifier_node)
    graph.add_node("adaptive_router_node", runtime.adaptive_router_node)
    graph.add_node("pattern_router_node", runtime.pattern_router_node)
    graph.add_node("strategy_orchestrator_node", runtime.strategy_orchestrator_node)
    graph.add_node("strategy_retriever_node", runtime.strategy_retriever_node)
    graph.add_node("strategy_context_builder_node", runtime.strategy_context_builder_node)
    graph.add_node("pattern_discovery_node", runtime.pattern_discovery_node)
    graph.add_node("pattern_context_builder_node", runtime.pattern_context_builder_node)
    graph.add_node("strategy_protocol_selector_node", runtime.strategy_protocol_selector_node)
    graph.add_node("strategy_protocol_executor_node", runtime.strategy_protocol_executor_node)
    graph.add_node("planner_node", runtime.planner_node)
    graph.add_node("context_builder_node", runtime.context_builder_node)
    graph.add_node("cache_lookup_node", runtime.cache_lookup_node)
    graph.add_node("solver_node", runtime.solver_node)
    graph.add_node("tool_router_node", runtime.tool_router_node)
    graph.add_node("tool_executor_node", runtime.tool_executor_node)
    graph.add_node("artifact_writer_node", runtime.artifact_writer_node)
    graph.add_node("hypothesis_registry_node", runtime.hypothesis_registry_node)
    graph.add_node("verifier_node", runtime.verifier_node)
    graph.add_node("critic_node", runtime.critic_node)
    graph.add_node("repair_router_node", runtime.repair_router_node)
    graph.add_node("finalizer_node", runtime.finalizer_node)
    graph.add_node("report_node", runtime.report_node)

    graph.add_edge(START, "initialize_state_node")
    graph.add_edge("initialize_state_node", "problem_classifier_node")
    graph.add_edge("problem_classifier_node", "adaptive_router_node")
    graph.add_edge("adaptive_router_node", "pattern_router_node")
    graph.add_edge("pattern_router_node", "strategy_orchestrator_node")
    graph.add_edge("strategy_orchestrator_node", "strategy_retriever_node")
    graph.add_edge("strategy_retriever_node", "strategy_context_builder_node")
    graph.add_edge("strategy_context_builder_node", "pattern_discovery_node")
    graph.add_edge("pattern_discovery_node", "pattern_context_builder_node")
    graph.add_edge("pattern_context_builder_node", "strategy_protocol_selector_node")
    graph.add_edge("strategy_protocol_selector_node", "strategy_protocol_executor_node")
    graph.add_edge("strategy_protocol_executor_node", "planner_node")
    graph.add_edge("planner_node", "context_builder_node")
    graph.add_edge("context_builder_node", "cache_lookup_node")
    graph.add_edge("cache_lookup_node", "solver_node")
    graph.add_edge("solver_node", "tool_router_node")
    graph.add_conditional_edges(
        "tool_router_node",
        route_after_tool_router,
        {"tool_executor_node": "tool_executor_node", "artifact_writer_node": "artifact_writer_node"},
    )
    graph.add_edge("tool_executor_node", "artifact_writer_node")
    graph.add_edge("artifact_writer_node", "hypothesis_registry_node")
    graph.add_edge("hypothesis_registry_node", "verifier_node")
    graph.add_conditional_edges(
        "verifier_node",
        route_after_verifier,
        {
            "finalizer_node": "finalizer_node",
            "repair_router_node": "repair_router_node",
            "critic_node": "critic_node",
        },
    )
    graph.add_edge("critic_node", "repair_router_node")
    graph.add_conditional_edges(
        "repair_router_node",
        route_after_repair,
        {"context_builder_node": "context_builder_node", "finalizer_node": "finalizer_node"},
    )
    graph.add_edge("finalizer_node", "report_node")
    graph.add_edge("report_node", END)
    return graph.compile()
