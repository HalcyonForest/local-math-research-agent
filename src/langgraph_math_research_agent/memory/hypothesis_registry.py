from __future__ import annotations

import json

from langgraph_math_research_agent.utils.hashing import normalized_hash
from langgraph_math_research_agent.utils.text import normalize_claim
from langgraph_math_research_agent.utils.timing import utc_now_iso

from .schemas import Hypothesis


class HypothesisRegistry:
    def __init__(self, hypotheses: list[dict] | None = None):
        self.hypotheses = list(hypotheses or [])

    def add_or_update(self, claim: str, evidence_artifact_ids: list[str] | None = None, related_research_node_ids: list[str] | None = None, confidence: float = 0.5) -> dict:
        normalized = normalize_claim(claim)
        for hyp in self.hypotheses:
            if hyp["normalized_claim"] == normalized:
                hyp["evidence_artifact_ids"] = sorted(set(hyp.get("evidence_artifact_ids", []) + (evidence_artifact_ids or [])))
                hyp["related_research_node_ids"] = sorted(set(hyp.get("related_research_node_ids", []) + (related_research_node_ids or [])))
                hyp["last_updated"] = utc_now_iso()
                return hyp
        hyp = Hypothesis(
            hypothesis_id=f"hyp_{normalized_hash(normalized)}",
            claim=claim,
            normalized_claim=normalized,
            evidence_artifact_ids=evidence_artifact_ids or [],
            related_research_node_ids=related_research_node_ids or [],
            confidence=confidence,
        ).to_dict()
        self.hypotheses.append(hyp)
        return hyp

    def mark(self, hypothesis_id: str, status: str, counterexample_artifact_id: str | None = None) -> None:
        for hyp in self.hypotheses:
            if hyp["hypothesis_id"] == hypothesis_id:
                hyp["status"] = status
                if counterexample_artifact_id:
                    hyp.setdefault("counterexample_artifact_ids", []).append(counterexample_artifact_id)
                hyp["last_updated"] = utc_now_iso()
                return
        raise KeyError(hypothesis_id)

    def selectable(self) -> list[dict]:
        return [h for h in self.hypotheses if h.get("status") in {"open", "testing", "verified"}]

    def refuted_or_abandoned(self) -> list[dict]:
        return [h for h in self.hypotheses if h.get("status") in {"refuted", "abandoned"}]

    def to_json(self) -> str:
        return json.dumps(self.hypotheses, sort_keys=True)

    @classmethod
    def from_json(cls, payload: str) -> "HypothesisRegistry":
        return cls(json.loads(payload))
