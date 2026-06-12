from __future__ import annotations

from langgraph_math_research_agent.evaluation.metrics import aggregate_metrics


def test_pattern_metrics_aggregate():
    metrics = aggregate_metrics([
        {
            "is_correct": True,
            "is_verified": True,
            "tool_applicable": False,
            "pattern_applicable": True,
            "pattern_types": ["sequence"],
            "pattern_artifact_count": 2,
            "pattern_context_chars": 100,
            "supporting_artifact_ids": ["pat"],
            "selection_basis": "evidence_tier",
        }
    ])
    assert metrics["pattern_applicable_count"] == 1
    assert metrics["pattern_heavy_accuracy"] == 1.0
    assert metrics["pattern_supported_candidate_rate"] == 1.0
