from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from langgraph_math_research_agent.utils.timing import utc_now_iso


ProtocolStatus = Literal["pending", "running", "completed", "failed", "skipped"]
ProtocolArtifactType = Literal[
    "SmallCaseTable",
    "PatternConjecture",
    "ModularConstraint",
    "CaseSplit",
    "InvariantCandidate",
    "ExtremalArgument",
    "BackwardChain",
    "Reparameterization",
    "EquationSetup",
    "BoundaryCheck",
    "StrategyFailure",
]

ALLOWED_ARTIFACT_TYPES = {
    "SmallCaseTable",
    "PatternConjecture",
    "ModularConstraint",
    "CaseSplit",
    "InvariantCandidate",
    "ExtremalArgument",
    "BackwardChain",
    "Reparameterization",
    "EquationSetup",
    "BoundaryCheck",
    "StrategyFailure",
}


@dataclass(frozen=True)
class ProtocolStep:
    step_id: str
    instruction: str
    required_output_fields: list[str]
    artifact_type: ProtocolArtifactType
    optional: bool = False
    failure_mode: str | None = None

    def __post_init__(self) -> None:
        if not self.step_id:
            raise ValueError("ProtocolStep.step_id is required")
        if not self.instruction:
            raise ValueError("ProtocolStep.instruction is required")
        if self.artifact_type not in ALLOWED_ARTIFACT_TYPES:
            raise ValueError(f"unsupported artifact type: {self.artifact_type}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class StrategyProtocol:
    protocol_id: str
    name: str
    strategy_ids: list[str]
    domains: list[str]
    problem_type_signals: list[str]
    max_steps: int
    protocol_steps: list[ProtocolStep]
    expected_artifact_types: list[str]
    verifier_hooks: list[str] = field(default_factory=list)
    token_budget: int = 1200

    def __post_init__(self) -> None:
        if not self.protocol_id:
            raise ValueError("StrategyProtocol.protocol_id is required")
        if not self.name:
            raise ValueError("StrategyProtocol.name is required")
        if not self.protocol_steps:
            raise ValueError("StrategyProtocol.protocol_steps must not be empty")
        invalid = set(self.expected_artifact_types) - ALLOWED_ARTIFACT_TYPES
        if invalid:
            raise ValueError(f"unsupported expected artifact types: {sorted(invalid)}")

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["protocol_steps"] = [step.to_dict() for step in self.protocol_steps]
        return data


@dataclass
class ProtocolArtifact:
    artifact_id: str
    artifact_type: ProtocolArtifactType
    content: dict[str, Any]
    source_protocol_id: str
    source_step_id: str
    confidence: float = 0.0
    created_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        if self.artifact_type not in ALLOWED_ARTIFACT_TYPES:
            raise ValueError(f"unsupported artifact type: {self.artifact_type}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ProtocolExecution:
    execution_id: str
    protocol_id: str
    selected_strategy_ids: list[str]
    status: ProtocolStatus = "pending"
    step_results: list[dict[str, Any]] = field(default_factory=list)
    produced_artifact_ids: list[str] = field(default_factory=list)
    summary: str = ""
    confidence: float = 0.0
    errors: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
