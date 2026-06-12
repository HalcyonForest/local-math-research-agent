from __future__ import annotations

import json

from langgraph_math_research_agent.patterns.modular import modular_pattern_scanner
from langgraph_math_research_agent.patterns.small_cases import small_case_generator


def test_small_case_generator_handles_alternating_sum():
    artifacts = small_case_generator("Compute 1-2+3-4+...+n.", {"problem_types": ["sequence_sum"]}, max_cases=6)
    kinds = {artifact["kind"] for artifact in artifacts}
    assert "SmallCaseTable" in kinds
    assert any(artifact["kind"] == "DifferenceTable" for artifact in artifacts)
    json.dumps(artifacts)


def test_modular_scanner_handles_digit_divisibility():
    artifact = modular_pattern_scanner(
        "Find the least positive integer multiple of 30 written with digits 0 and 2.",
        {"problem_types": ["digit_divisibility"]},
    )
    assert artifact["kind"] == "ModularPattern"
    assert artifact["data"]["divisor"] == 30
    json.dumps(artifact)


def test_unknown_problem_returns_pattern_failure():
    artifacts = small_case_generator("A strange prose puzzle with no parameters.", {"problem_types": ["unknown"]})
    assert artifacts[0]["kind"] == "PatternFailure"
