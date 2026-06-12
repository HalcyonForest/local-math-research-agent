from __future__ import annotations

import json

from langgraph_math_research_agent.memory.pattern_artifacts import PatternArtifact


def test_pattern_artifact_serializes_to_json():
    artifact = PatternArtifact.create(
        kind="SmallCaseTable",
        source_tool="small_case_generator",
        problem_id="p",
        data={"cases": [{"n": 1, "value": 1}]},
        conjecture="small cases suggest a pattern",
        confidence=0.5,
    )
    payload = artifact.to_dict()
    assert payload["kind"] == "SmallCaseTable"
    assert "target" not in json.dumps(payload).lower()
    json.dumps(payload)
