from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal


StrategyBank = Literal["research_paradigms", "olympiad_techniques"]
StrategyDomain = Literal[
    "general",
    "algebra",
    "number_theory",
    "geometry",
    "combinatorics",
    "probability",
    "precalculus",
    "intermediate_algebra",
    "inequalities",
    "functional_equations",
    "unknown",
]
TechniqueType = Literal[
    "research_paradigm",
    "olympiad_technique",
    "verification_heuristic",
    "transformation_pattern",
]


REQUIRED_LIST_FIELDS = [
    "when_to_use",
    "signals",
    "key_questions",
    "procedure",
    "anti_patterns",
    "tags",
]


@dataclass(frozen=True)
class StrategyCard:
    strategy_id: str
    name: str
    bank: StrategyBank
    domain: StrategyDomain
    technique_type: TechniqueType
    when_to_use: list[str]
    signals: list[str]
    key_questions: list[str]
    procedure: list[str]
    anti_patterns: list[str]
    example_sketch: str
    tags: list[str]
    difficulty: int
    token_budget: int

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "StrategyCard":
        missing = [field for field in cls.__dataclass_fields__ if field not in payload]
        if missing:
            raise ValueError(f"strategy card missing fields: {', '.join(missing)}")
        for field in REQUIRED_LIST_FIELDS:
            if not isinstance(payload.get(field), list) or not payload[field]:
                raise ValueError(f"strategy card {payload.get('strategy_id')} has invalid {field}")
        difficulty = int(payload["difficulty"])
        if difficulty < 1 or difficulty > 5:
            raise ValueError(f"strategy card {payload.get('strategy_id')} difficulty must be 1..5")
        token_budget = int(payload["token_budget"])
        if token_budget <= 0:
            raise ValueError(f"strategy card {payload.get('strategy_id')} token_budget must be positive")
        return cls(
            strategy_id=str(payload["strategy_id"]),
            name=str(payload["name"]),
            bank=payload["bank"],
            domain=payload["domain"],
            technique_type=payload["technique_type"],
            when_to_use=[str(x) for x in payload["when_to_use"]],
            signals=[str(x) for x in payload["signals"]],
            key_questions=[str(x) for x in payload["key_questions"]],
            procedure=[str(x) for x in payload["procedure"]],
            anti_patterns=[str(x) for x in payload["anti_patterns"]],
            example_sketch=str(payload["example_sketch"]),
            tags=[str(x) for x in payload["tags"]],
            difficulty=difficulty,
            token_budget=token_budget,
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
