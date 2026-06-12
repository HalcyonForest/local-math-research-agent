from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from langgraph_math_research_agent.verification.answer_extractor import normalize_answer


EvidenceTier = Literal[
    "falsified",
    "unverified",
    "weak_support",
    "finite_support",
    "symbolic_support",
    "multi_support",
    "formal_support",
]

TIER_RANK: dict[EvidenceTier, int] = {
    "falsified": -1,
    "unverified": 0,
    "weak_support": 1,
    "finite_support": 2,
    "symbolic_support": 3,
    "multi_support": 4,
    "formal_support": 5,
}


@dataclass(frozen=True)
class EvidenceReport:
    candidate_id: str
    tier: EvidenceTier
    evidence_score: float = 0.0
    supporting_artifact_ids: list[str] = field(default_factory=list)
    contradicting_artifact_ids: list[str] = field(default_factory=list)
    open_obligations: list[str] = field(default_factory=list)
    passed_checks: list[str] = field(default_factory=list)
    failed_checks: list[str] = field(default_factory=list)
    summary: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evidence_tier_rank(tier: str | None) -> int:
    return TIER_RANK.get(tier or "unverified", 0)


def candidate_matches_pattern(candidate: dict[str, Any], artifact: dict[str, Any]) -> bool:
    answer = normalize_answer(candidate.get("answer"))
    if not answer:
        return False
    for key in ("exact_form", "conjecture"):
        value = artifact.get(key)
        if value is not None and normalize_answer(value) == answer:
            return True
    data = artifact.get("data") or {}
    for key in ("answer", "candidate", "value"):
        if key in data and normalize_answer(data.get(key)) == answer:
            return True
    return False


def build_evidence_report(candidate: dict[str, Any], pattern_artifacts: list[dict[str, Any]], checker_results: dict[str, Any] | None = None) -> EvidenceReport:
    checker_results = checker_results or {}
    supporting: list[str] = []
    contradicting: list[str] = []
    open_obligations: list[str] = []
    passed_checks: list[str] = []
    failed_checks: list[str] = []

    for artifact in pattern_artifacts or []:
        artifact_id = str(artifact.get("artifact_id") or "")
        if not artifact_id:
            continue
        if artifact.get("kind") == "Counterexample" and candidate_matches_pattern(candidate, artifact):
            contradicting.append(artifact_id)
            failed_checks.append("counterexample")
        elif artifact.get("kind") != "PatternFailure" and not artifact.get("rejected") and candidate_matches_pattern(candidate, artifact):
            supporting.append(artifact_id)
            passed_checks.append(str(artifact.get("kind") or "pattern"))
            open_obligations.extend(artifact.get("proof_obligations") or [])

    checker_status = checker_results.get("status")
    checker_score = float(checker_results.get("evidence_score") or candidate.get("evidence_score") or 0.0)
    if checker_status == "failed":
        failed_checks.append("candidate_checker")
        tier: EvidenceTier = "falsified"
    elif contradicting:
        tier = "falsified"
    elif checker_status == "passed" and checker_score >= 0.85 and supporting:
        tier = "multi_support"
    elif checker_status == "passed" and checker_score >= 0.85:
        tier = "symbolic_support"
    elif supporting:
        tier = "finite_support"
    elif checker_score > 0:
        tier = "weak_support"
    else:
        tier = "unverified"

    artifact_score = min(0.7, 0.25 * len(supporting))
    if tier == "falsified":
        score = 0.0
    else:
        score = max(checker_score, artifact_score)
    return EvidenceReport(
        candidate_id=str(candidate.get("candidate_id") or ""),
        tier=tier,
        evidence_score=round(score, 3),
        supporting_artifact_ids=supporting,
        contradicting_artifact_ids=contradicting,
        open_obligations=sorted(set(open_obligations)),
        passed_checks=sorted(set(passed_checks)),
        failed_checks=sorted(set(failed_checks)),
        summary=_summary(tier, supporting, contradicting, checker_status),
    )


def _summary(tier: EvidenceTier, supporting: list[str], contradicting: list[str], checker_status: str | None) -> str:
    if tier == "falsified":
        return "Candidate was falsified by checker or counterexample."
    if supporting:
        return f"Candidate is supported by {len(supporting)} target-free pattern artifact(s)."
    if checker_status == "passed":
        return "Candidate passed target-free checker evidence."
    return "No strong target-free evidence."
