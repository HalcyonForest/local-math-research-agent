from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from langgraph_math_research_agent.utils.hashing import stable_hash
from langgraph_math_research_agent.utils.timing import utc_now_iso


PatternArtifactKind = Literal[
    "SmallCaseTable",
    "DifferenceTable",
    "ModularPattern",
    "ParityPattern",
    "RecurrenceCandidate",
    "PolynomialFit",
    "RationalFit",
    "BoundObservation",
    "Counterexample",
    "PatternFailure",
]


@dataclass(frozen=True)
class PatternArtifact:
    artifact_id: str
    kind: PatternArtifactKind
    problem_id: str | None
    source_tool: str
    inputs: dict[str, Any] = field(default_factory=dict)
    data: dict[str, Any] = field(default_factory=dict)
    conjecture: str | None = None
    exact_form: str | None = None
    support_cases: list[dict[str, Any]] = field(default_factory=list)
    holdout_checks: list[dict[str, Any]] = field(default_factory=list)
    confidence: float = 0.0
    proof_obligations: list[str] = field(default_factory=list)
    rejected: bool = False
    rejection_reason: str | None = None
    created_at: str = field(default_factory=utc_now_iso)

    @classmethod
    def create(
        cls,
        *,
        kind: PatternArtifactKind,
        source_tool: str,
        problem_id: str | None = None,
        inputs: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        conjecture: str | None = None,
        exact_form: str | None = None,
        support_cases: list[dict[str, Any]] | None = None,
        holdout_checks: list[dict[str, Any]] | None = None,
        confidence: float = 0.0,
        proof_obligations: list[str] | None = None,
        rejected: bool = False,
        rejection_reason: str | None = None,
    ) -> "PatternArtifact":
        payload = {
            "kind": kind,
            "source_tool": source_tool,
            "problem_id": problem_id,
            "inputs": inputs or {},
            "data": data or {},
            "conjecture": conjecture,
            "exact_form": exact_form,
        }
        return cls(
            artifact_id=f"pat_{stable_hash(payload)}",
            kind=kind,
            problem_id=problem_id,
            source_tool=source_tool,
            inputs=inputs or {},
            data=data or {},
            conjecture=conjecture,
            exact_form=exact_form,
            support_cases=support_cases or [],
            holdout_checks=holdout_checks or [],
            confidence=round(float(confidence), 3),
            proof_obligations=proof_obligations or [],
            rejected=rejected,
            rejection_reason=rejection_reason,
        )

    @classmethod
    def failure(cls, source_tool: str, reason: str, *, problem_id: str | None = None, inputs: dict[str, Any] | None = None) -> "PatternArtifact":
        return cls.create(
            kind="PatternFailure",
            source_tool=source_tool,
            problem_id=problem_id,
            inputs=inputs or {},
            data={"reason": reason},
            confidence=0.0,
            rejected=True,
            rejection_reason=reason,
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
