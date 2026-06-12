from __future__ import annotations

from dataclasses import dataclass, field

from langgraph_math_research_agent.utils.timing import utc_now_iso


@dataclass
class TraceEvent:
    run_id: str
    problem_id: str
    node_id: str
    step: int
    timestamp: str = field(default_factory=utc_now_iso)
    details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return self.__dict__.copy()
