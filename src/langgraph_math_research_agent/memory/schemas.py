from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from langgraph_math_research_agent.utils.timing import utc_now_iso


@dataclass
class Artifact:
    artifact_id: str
    artifact_type: str
    content: Any
    status: str = "unverified"
    provenance: dict = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now_iso)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return self.__dict__.copy()


@dataclass
class Hypothesis:
    hypothesis_id: str
    claim: str
    normalized_claim: str
    status: str = "open"
    evidence_artifact_ids: list[str] = field(default_factory=list)
    counterexample_artifact_ids: list[str] = field(default_factory=list)
    related_research_node_ids: list[str] = field(default_factory=list)
    confidence: float = 0.5
    last_updated: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict:
        return self.__dict__.copy()
