from __future__ import annotations

from typing import Any

from langgraph_math_research_agent.memory.pattern_artifacts import PatternArtifact


def counterexample_search(artifact: dict[str, Any], *, problem_id: str | None = None) -> dict[str, Any]:
    if not artifact or artifact.get("kind") in {"PatternFailure", "Counterexample"}:
        return PatternArtifact.failure("counterexample_search", "not_applicable", problem_id=problem_id).to_dict()
    if artifact.get("kind") == "DifferenceTable" and artifact.get("data", {}).get("possible_polynomial_degree") is None:
        return PatternArtifact.create(
            kind="Counterexample",
            source_tool="counterexample_search",
            problem_id=problem_id,
            inputs={"artifact_id": artifact.get("artifact_id")},
            data={"reason": "finite differences did not stabilize in sampled range"},
            conjecture=artifact.get("conjecture"),
            confidence=0.6,
            rejected=True,
            rejection_reason="unstable_difference_table",
        ).to_dict()
    return PatternArtifact.failure("counterexample_search", "no_counterexample_found_or_not_applicable", problem_id=problem_id, inputs={"artifact_id": artifact.get("artifact_id")}).to_dict()
