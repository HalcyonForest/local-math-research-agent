from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class ResearchNodeModel:
    node_id: str
    title: str
    objective: str
    dependencies: list[str] = field(default_factory=list)
    expected_artifact_type: str = "Artifact"
    allowed_tools: list[str] = field(default_factory=list)
    max_llm_calls: int = 1
    max_tool_calls: int = 0
    status: str = "pending"
    produced_artifact_ids: list[str] = field(default_factory=list)
    failure_reason: str | None = None

    def to_dict(self) -> dict:
        return self.__dict__.copy()


class ResearchDAG:
    def __init__(self, nodes: list[dict] | None = None):
        self.nodes = {n["node_id"]: ResearchNodeModel(**{**n, "status": n.get("status", "pending")}) for n in (nodes or [])}
        self.validate()

    def validate(self) -> None:
        for node in self.nodes.values():
            for dep in node.dependencies:
                if dep not in self.nodes:
                    raise ValueError(f"Unknown dependency {dep} for node {node.node_id}")
        self._detect_cycles()

    def _detect_cycles(self) -> None:
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(node_id: str) -> None:
            if node_id in visiting:
                raise ValueError(f"Cycle detected at {node_id}")
            if node_id in visited:
                return
            visiting.add(node_id)
            for dep in self.nodes[node_id].dependencies:
                visit(dep)
            visiting.remove(node_id)
            visited.add(node_id)

        for node_id in self.nodes:
            visit(node_id)

    def ready_nodes(self) -> list[dict]:
        ready = []
        for node in self.nodes.values():
            if node.status != "pending":
                continue
            if all(self.nodes[dep].status in {"completed", "verified"} for dep in node.dependencies):
                ready.append(node.to_dict())
        return ready

    def mark(self, node_id: str, status: str, artifact_id: str | None = None, failure_reason: str | None = None) -> None:
        node = self.nodes[node_id]
        node.status = status
        node.failure_reason = failure_reason
        if artifact_id:
            node.produced_artifact_ids.append(artifact_id)

    def failed_for_repair(self, node_id: str) -> None:
        self.nodes[node_id].status = "pending"
        self.nodes[node_id].failure_reason = "routed_for_repair"

    def to_dict(self) -> dict:
        return {"nodes": [n.to_dict() for n in self.nodes.values()]}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True)

    @classmethod
    def from_json(cls, payload: str) -> "ResearchDAG":
        return cls(json.loads(payload)["nodes"])
