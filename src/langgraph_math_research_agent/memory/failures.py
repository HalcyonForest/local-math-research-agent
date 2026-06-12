from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from langgraph_math_research_agent.utils.hashing import stable_hash
from langgraph_math_research_agent.utils.timing import utc_now_iso


FailureFamily = Literal[
    "spurious_pattern",
    "failed_parse",
    "verifier_failed",
    "duplicate_candidate",
    "unsupported_repair",
    "tool_not_applicable",
    "pattern_not_applicable",
    "contradiction_found",
    "unknown",
]


@dataclass(frozen=True)
class FailureSignature:
    signature_id: str
    family: FailureFamily
    trigger: str
    candidate_id: str | None = None
    artifact_id: str | None = None
    banned_for_branches: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now_iso)

    @classmethod
    def create(
        cls,
        *,
        family: FailureFamily,
        trigger: str,
        candidate_id: str | None = None,
        artifact_id: str | None = None,
        banned_for_branches: list[str] | None = None,
    ) -> "FailureSignature":
        payload = {"family": family, "trigger": trigger, "candidate_id": candidate_id, "artifact_id": artifact_id}
        return cls(
            signature_id=f"fail_{stable_hash(payload)}",
            family=family,
            trigger=trigger,
            candidate_id=candidate_id,
            artifact_id=artifact_id,
            banned_for_branches=banned_for_branches or [],
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
