from __future__ import annotations

import json

from langgraph_math_research_agent.verification.evidence import build_evidence_report, evidence_tier_rank


def test_evidence_tier_ranking():
    assert evidence_tier_rank("finite_support") > evidence_tier_rank("unverified")
    assert evidence_tier_rank("falsified") < evidence_tier_rank("unverified")


def test_pattern_supported_candidate_gets_finite_support():
    report = build_evidence_report(
        {"candidate_id": "c", "answer": "6"},
        [{"artifact_id": "pat", "kind": "SmallCaseTable", "exact_form": "6", "proof_obligations": ["prove pattern"]}],
    )
    assert report.tier == "finite_support"
    assert report.supporting_artifact_ids == ["pat"]
    json.dumps(report.to_dict())


def test_counterexample_falsifies_candidate():
    report = build_evidence_report(
        {"candidate_id": "c", "answer": "6"},
        [{"artifact_id": "bad", "kind": "Counterexample", "exact_form": "6"}],
    )
    assert report.tier == "falsified"
