from __future__ import annotations

import pytest

from langgraph_math_research_agent.graph.dag import ResearchDAG


def test_dag_detects_cycles():
    with pytest.raises(ValueError):
        ResearchDAG([
            {"node_id": "a", "title": "a", "objective": "a", "dependencies": ["b"]},
            {"node_id": "b", "title": "b", "objective": "b", "dependencies": ["a"]},
        ])


def test_scheduler_dependency_ready_and_serialization():
    dag = ResearchDAG([
        {"node_id": "a", "title": "a", "objective": "a", "dependencies": []},
        {"node_id": "b", "title": "b", "objective": "b", "dependencies": ["a"]},
    ])
    assert [n["node_id"] for n in dag.ready_nodes()] == ["a"]
    dag.mark("a", "completed")
    assert [n["node_id"] for n in dag.ready_nodes()] == ["b"]
    assert ResearchDAG.from_json(dag.to_json()).to_dict()["nodes"][0]["node_id"] == "a"


def test_failed_node_can_be_routed_for_repair():
    dag = ResearchDAG([{"node_id": "a", "title": "a", "objective": "a", "dependencies": []}])
    dag.mark("a", "failed")
    dag.failed_for_repair("a")
    assert dag.nodes["a"].status == "pending"
