from __future__ import annotations

import json

from langgraph_math_research_agent.graph.strategy_protocol_executor import build_protocol_context, execute_strategy_protocols, select_strategy_protocols
from langgraph_math_research_agent.models.fake import FakeModelAdapter


def _state() -> dict:
    return {
        "run_id": "r",
        "problem_id": "p",
        "problem": "Find the next term of 1, 2, 4, 8.",
        "selected_strategy_ids": ["try_small_cases"],
        "problem_classification": {"domain": "general", "problem_types": ["unknown"]},
        "enable_strategy_protocols": True,
        "protocol_events": [],
        "protocol_executions": [],
        "protocol_artifacts": [],
        "artifacts": [],
        "llm_calls": [],
        "budget": {"max_llm_calls": 4, "llm_calls_used": 0},
    }


def test_protocol_executor_creates_artifact_from_structured_output():
    state = _state()
    selected = select_strategy_protocols(state, max_protocols=1)
    state.update(selected)
    model = FakeModelAdapter(responses=[json.dumps({
        "summary": "small cases show doubling",
        "confidence": 0.7,
        "step_results": [{"step_id": "compute_cases"}],
        "artifacts": [
            {"artifact_type": "PatternConjecture", "source_step_id": "infer_pattern", "content": {"conjecture": "double each time; answer 16"}, "confidence": 0.7}
        ],
    })])
    out = execute_strategy_protocols(state, model)
    assert out["protocol_executions"][0]["status"] == "completed"
    assert out["protocol_artifacts"][0]["artifact_type"] == "PatternConjecture"
    assert "Protocol evidence" in out["protocol_context"]


def test_malformed_protocol_output_creates_strategy_failure():
    state = _state()
    state.update(select_strategy_protocols(state, max_protocols=1))
    out = execute_strategy_protocols(state, FakeModelAdapter(responses=["not json"]))
    assert out["protocol_executions"][0]["status"] == "failed"
    assert out["protocol_artifacts"][0]["artifact_type"] == "StrategyFailure"


def test_protocol_context_is_empty_without_useful_artifacts():
    assert build_protocol_context([{"artifact_type": "StrategyFailure"}], []) == ""
