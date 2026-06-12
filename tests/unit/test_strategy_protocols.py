from __future__ import annotations

import json

import pytest

from langgraph_math_research_agent.graph.strategy_protocols import ProtocolArtifact, ProtocolExecution, ProtocolStep, StrategyProtocol


def test_protocol_schema_serializes():
    protocol = StrategyProtocol(
        protocol_id="p",
        name="Protocol",
        strategy_ids=["try_small_cases"],
        domains=["general"],
        problem_type_signals=["unknown"],
        max_steps=1,
        protocol_steps=[ProtocolStep("s", "do step", ["field"], "SmallCaseTable")],
        expected_artifact_types=["SmallCaseTable"],
    )
    payload = protocol.to_dict()
    assert payload["protocol_id"] == "p"
    json.dumps(payload)


def test_invalid_artifact_type_fails():
    with pytest.raises(ValueError):
        ProtocolStep("s", "bad", [], "TargetAnswer")  # type: ignore[arg-type]


def test_protocol_execution_and_artifact_serialize_without_target_fields():
    execution = ProtocolExecution("e", "p", ["try_small_cases"], status="completed")
    artifact = ProtocolArtifact("a", "PatternConjecture", {"conjecture": "n+1"}, "p", "s", 0.5)
    blob = json.dumps({"execution": execution.to_dict(), "artifact": artifact.to_dict()})
    assert "target" not in blob.lower()
