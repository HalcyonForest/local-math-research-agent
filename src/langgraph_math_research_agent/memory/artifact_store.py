from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from langgraph_math_research_agent.utils.hashing import stable_hash
from langgraph_math_research_agent.utils.timing import utc_now_iso

from .schemas import Artifact


class ArtifactStore:
    def __init__(self, artifacts: list[dict] | None = None):
        self.artifacts = list(artifacts or [])

    def add_artifact(self, artifact_type: str, content: Any, provenance: dict | None = None, status: str = "unverified", metadata: dict | None = None) -> dict:
        artifact = Artifact(
            artifact_id=f"art_{stable_hash({'type': artifact_type, 'content': content, 'n': len(self.artifacts)})}",
            artifact_type=artifact_type,
            content=content,
            status=status,
            provenance=provenance or {},
            created_at=utc_now_iso(),
            metadata=metadata or {},
        ).to_dict()
        self.artifacts.append(artifact)
        return artifact

    def update_status(self, artifact_id: str, status: str) -> None:
        for artifact in self.artifacts:
            if artifact["artifact_id"] == artifact_id:
                artifact["status"] = status
                return
        raise KeyError(artifact_id)

    def query_by_type(self, artifact_type: str) -> list[dict]:
        return [a for a in self.artifacts if a.get("artifact_type") == artifact_type]

    def query_by_status(self, status: str) -> list[dict]:
        return [a for a in self.artifacts if a.get("status") == status]

    def query_by_research_node(self, node_id: str) -> list[dict]:
        return [a for a in self.artifacts if a.get("provenance", {}).get("source_research_node_id") == node_id]

    def export_jsonl(self, path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8") as f:
            for artifact in self.artifacts:
                f.write(json.dumps(artifact, sort_keys=True, default=str) + "\n")

    @classmethod
    def load_jsonl(cls, path: str | Path) -> "ArtifactStore":
        artifacts = []
        with Path(path).open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    artifacts.append(json.loads(line))
        return cls(artifacts)
