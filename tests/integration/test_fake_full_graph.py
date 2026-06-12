from __future__ import annotations

import json

from langgraph_math_research_agent.config import HarnessConfig
from langgraph_math_research_agent.graph.build_graph import build_graph
from langgraph_math_research_agent.graph.state import make_initial_state
from langgraph_math_research_agent.models.fake import FakeModelAdapter, default_plan


def test_fake_full_graph_runs_and_writes_trace():
    model = FakeModelAdapter()
    graph = build_graph(model, HarnessConfig())
    state = make_initial_state(run_id="r", problem_id="p", problem="Compute 2 + 2.", target_answer="4")
    final = graph.invoke(state, config={"recursion_limit": 50})
    assert final["final_answer"] == "4"
    assert final["is_correct"] is None
    assert any(e["node_id"] == "planner_node" for e in final["trace_events"])


def test_repair_loop_wrong_then_correct():
    responses = [
        json.dumps(default_plan()),
        "Reasoning: mistake.\nFinal answer: 5",
        "Reasoning: repaired.\nFinal answer: 4",
    ]
    model = FakeModelAdapter(responses=responses)
    graph = build_graph(model, HarnessConfig())
    state = make_initial_state(run_id="r", problem_id="p", problem="Compute 2 + 2.", target_answer="4", max_llm_calls=6)
    final = graph.invoke(state, config={"recursion_limit": 40})
    assert final["final_answer"] == "4"
    assert final["is_correct"] is None
    assert final["is_verified"] is False
    assert final["metrics"]["repairs"] >= 1
    assert final["metrics"]["critic_call_count"] == 1
    assert any(r["status"] == "failed" for r in final["verifier_results"])
