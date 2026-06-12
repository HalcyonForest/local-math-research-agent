from __future__ import annotations

from typing import Any

from langgraph_math_research_agent.patterns.counterexamples import counterexample_search
from langgraph_math_research_agent.patterns.modular import modular_pattern_scanner, parity_pattern_scanner
from langgraph_math_research_agent.patterns.small_cases import small_case_generator


def run_pattern_discovery_tools(
    problem: str,
    classification: dict[str, Any],
    *,
    problem_id: str | None = None,
    pattern_types: list[str] | None = None,
    max_tools: int = 3,
) -> list[dict[str, Any]]:
    pattern_types = pattern_types or []
    artifacts: list[dict[str, Any]] = []
    if max_tools <= 0:
        return artifacts

    if _needs_small_cases(pattern_types):
        artifacts.extend(small_case_generator(problem, classification, problem_id=problem_id))
    if len(_useful(artifacts)) >= max_tools:
        return artifacts[:max_tools]

    if _needs_modular(pattern_types):
        artifacts.append(modular_pattern_scanner(problem, classification, problem_id=problem_id))
        artifacts.append(parity_pattern_scanner(problem, classification, problem_id=problem_id))
    if len(_useful(artifacts)) >= max_tools:
        return artifacts[:max_tools]

    for artifact in list(artifacts):
        if len(artifacts) >= max_tools:
            break
        if artifact.get("kind") != "PatternFailure":
            artifacts.append(counterexample_search(artifact, problem_id=problem_id))
    return artifacts[:max_tools]


def _needs_small_cases(pattern_types: list[str]) -> bool:
    return bool(set(pattern_types) & {"small_cases", "sequence", "probability", "unknown_abstract", "digit_constraints"})


def _needs_modular(pattern_types: list[str]) -> bool:
    return bool(set(pattern_types) & {"modular", "digit_constraints", "parity"})


def _useful(artifacts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [a for a in artifacts if a.get("kind") != "PatternFailure"]
