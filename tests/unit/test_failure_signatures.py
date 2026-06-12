from __future__ import annotations

import json

from langgraph_math_research_agent.memory.failures import FailureSignature


def test_failure_signature_serializes_to_json():
    signature = FailureSignature.create(family="pattern_not_applicable", trigger="no pattern signals")
    payload = signature.to_dict()
    assert payload["family"] == "pattern_not_applicable"
    json.dumps(payload)
