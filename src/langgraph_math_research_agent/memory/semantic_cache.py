from __future__ import annotations

import json

from langgraph_math_research_agent.utils.hashing import stable_hash
from langgraph_math_research_agent.utils.text import normalize_text
from langgraph_math_research_agent.utils.timing import utc_now_iso


class SemanticResearchCache:
    def __init__(self, entries: list[dict] | None = None, enabled: bool = True):
        self.entries = list(entries or [])
        self.enabled = enabled

    def key(self, operation_type: str, input_summary: str) -> str:
        return stable_hash({"operation_type": operation_type, "normalized_input": normalize_text(input_summary).lower()})

    def lookup(self, operation_type: str, input_summary: str) -> dict | None:
        if not self.enabled:
            return None
        cache_id = self.key(operation_type, input_summary)
        for entry in self.entries:
            if entry["cache_id"] == cache_id:
                entry["hit_count"] = int(entry.get("hit_count", 0)) + 1
                return entry
        return None

    def add(self, operation_type: str, input_summary: str, result_artifact_ids: list[str], status: str = "completed") -> dict:
        entry = {
            "cache_id": self.key(operation_type, input_summary),
            "operation_type": operation_type,
            "input_summary": input_summary,
            "normalized_input": normalize_text(input_summary).lower(),
            "result_artifact_ids": result_artifact_ids,
            "status": status,
            "timestamp": utc_now_iso(),
            "hit_count": 0,
        }
        self.entries.append(entry)
        return entry

    def to_json(self) -> str:
        return json.dumps(self.entries, sort_keys=True)

    @classmethod
    def from_json(cls, payload: str, enabled: bool = True) -> "SemanticResearchCache":
        return cls(json.loads(payload), enabled=enabled)
