from __future__ import annotations

import json
import re
from typing import Any

from langgraph_math_research_agent.memory.artifact_store import ArtifactStore
from langgraph_math_research_agent.utils.hashing import stable_hash
from langgraph_math_research_agent.utils.text import truncate
from langgraph_math_research_agent.utils.timing import utc_now_iso

from .strategy_protocol_registry import select_protocols
from .strategy_protocols import ProtocolArtifact, ProtocolExecution, StrategyProtocol


def select_strategy_protocols(state: dict, *, max_protocols: int = 2, control: str = "relevant") -> dict:
    if not state.get("enable_strategy_protocols"):
        return {
            "selected_protocol_ids": [],
            "protocol_applicable": False,
            "protocol_events": [*state.get("protocol_events", []), {"event": "selector_skipped", "reason": "disabled", "created_at": utc_now_iso()}],
        }
    protocols = select_protocols(
        state.get("selected_strategy_ids", []),
        state.get("problem_classification", {}),
        max_protocols=max_protocols,
        control=control,
    )
    events = [
        *state.get("protocol_events", []),
        {
            "event": "selected",
            "selected_protocol_ids": [p.protocol_id for p in protocols],
            "control": control,
            "created_at": utc_now_iso(),
        },
    ]
    return {
        "selected_protocol_ids": [p.protocol_id for p in protocols],
        "selected_protocol_defs": [p.to_dict() for p in protocols],
        "protocol_applicable": bool(protocols),
        "protocol_events": events,
    }


def execute_strategy_protocols(state: dict, model) -> dict:
    protocol_defs = state.get("selected_protocol_defs") or []
    if not state.get("enable_strategy_protocols") or not protocol_defs:
        return {
            "protocol_context": None,
            "protocol_events": [
                *state.get("protocol_events", []),
                {"event": "executor_skipped", "reason": "no_protocols", "created_at": utc_now_iso()},
            ],
        }

    executions = list(state.get("protocol_executions", []))
    protocol_artifacts = list(state.get("protocol_artifacts", []))
    artifact_store = ArtifactStore(state.get("artifacts", []))
    llm_calls = list(state.get("llm_calls", []))
    budget = dict(state.get("budget", {}))
    max_calls = int(budget.get("max_llm_calls", 0))
    used_calls = int(budget.get("llm_calls_used", 0))

    for protocol_def in protocol_defs:
        if max_calls and used_calls >= max_calls:
            break
        protocol = _protocol_from_dict(protocol_def)
        execution_id = f"protoexec_{stable_hash({'run': state.get('run_id'), 'p': protocol.protocol_id, 'n': len(executions)})}"
        prompt = _protocol_prompt(state, protocol)
        llm_call_id = f"llm_{len(llm_calls)}"
        response = model.invoke(prompt)
        used_calls += 1
        budget["llm_calls_used"] = used_calls
        llm_calls.append({"llm_call_id": llm_call_id, "node": "strategy_protocol_executor_node", "prompt": "strategy_protocol", "response": response.content})

        execution = ProtocolExecution(
            execution_id=execution_id,
            protocol_id=protocol.protocol_id,
            selected_strategy_ids=list(state.get("selected_strategy_ids", [])),
            status="running",
        )
        try:
            payload = _json_from_text(response.content)
            step_results = payload.get("step_results") or payload.get("steps") or []
            artifacts = _artifacts_from_payload(state, protocol, payload, step_results)
            if not artifacts:
                artifacts = [_failure_artifact(state, protocol, "empty_protocol_artifacts", response.content)]
            execution.status = "completed" if any(a.artifact_type != "StrategyFailure" for a in artifacts) else "failed"
            execution.step_results = step_results if isinstance(step_results, list) else []
            execution.summary = truncate(str(payload.get("summary") or ""), 500)
            execution.confidence = float(payload.get("confidence") or 0.0)
        except Exception as exc:
            artifacts = [_failure_artifact(state, protocol, f"{type(exc).__name__}: {exc}", response.content)]
            execution.status = "failed"
            execution.summary = "Protocol output could not be parsed."
            execution.errors.append({"type": type(exc).__name__, "message": str(exc)})

        for artifact in artifacts:
            artifact_dict = artifact.to_dict()
            protocol_artifacts.append(artifact_dict)
            stored = artifact_store.add_artifact(
                artifact.artifact_type,
                artifact_dict,
                provenance={
                    "source_graph_node": "strategy_protocol_executor_node",
                    "source_protocol_id": protocol.protocol_id,
                    "source_llm_call_id": llm_call_id,
                    "parent_artifact_ids": [],
                },
                status="unverified" if artifact.artifact_type != "StrategyFailure" else "failed",
                metadata={"protocol_execution_id": execution_id},
            )
            execution.produced_artifact_ids.append(stored["artifact_id"])
        executions.append(execution.to_dict())

    context = build_protocol_context(protocol_artifacts, executions)
    events = [
        *state.get("protocol_events", []),
        {
            "event": "executed",
            "selected_protocol_ids": state.get("selected_protocol_ids", []),
            "execution_count": len(executions),
            "artifact_count": len(protocol_artifacts),
            "created_at": utc_now_iso(),
        },
    ]
    return {
        "protocol_executions": executions,
        "protocol_artifacts": protocol_artifacts,
        "protocol_context": context or None,
        "protocol_events": events,
        "artifacts": artifact_store.artifacts,
        "llm_calls": llm_calls,
        "budget": budget,
    }


def build_protocol_context(protocol_artifacts: list[dict], executions: list[dict], *, max_chars: int = 2200) -> str:
    useful = [artifact for artifact in protocol_artifacts if artifact.get("artifact_type") != "StrategyFailure"]
    if not useful:
        return ""
    lines = ["Protocol evidence from executed reasoning strategies:"]
    protocol_ids = sorted({e.get("protocol_id") for e in executions if e.get("protocol_id")})
    if protocol_ids:
        lines.append(f"Selected protocols: {', '.join(protocol_ids)}")
    for artifact in useful[:6]:
        content = artifact.get("content", {})
        lines.append(
            "- {typ} from {pid}: {content}".format(
                typ=artifact.get("artifact_type"),
                pid=artifact.get("source_protocol_id"),
                content=truncate(json.dumps(content, default=str), 320),
            )
        )
    lines.append("Use protocol artifacts as evidence, but verify them; discard irrelevant or wrong artifacts.")
    return truncate("\n".join(lines), max_chars)


def protocol_support_for_candidate(candidate: dict, protocol_artifacts: list[dict]) -> dict:
    answer = str(candidate.get("answer") or "").strip()
    useful = [a for a in protocol_artifacts or [] if a.get("artifact_type") != "StrategyFailure"]
    if not answer or not useful:
        return {"score": 0.0, "summary": "No protocol evidence.", "artifact_ids": []}
    matched = []
    for artifact in useful:
        blob = json.dumps(artifact.get("content", {}), default=str)
        if answer and answer in blob:
            matched.append(artifact.get("artifact_id"))
    if matched:
        return {"score": 0.62, "summary": "Candidate answer appears in protocol artifact content.", "artifact_ids": matched}
    return {"score": 0.28, "summary": "Protocol artifacts exist but do not directly support the candidate answer.", "artifact_ids": []}


def _protocol_prompt(state: dict, protocol: StrategyProtocol) -> str:
    step_hints = "; ".join(step.instruction for step in protocol.protocol_steps[:2])
    artifact_type = protocol.expected_artifact_types[0]
    return (
        "Return ONLY one-line compact JSON, no markdown, no prose.\n"
        f"Problem: {truncate(str(state.get('problem')), 650)}\n"
        f"Protocol: {protocol.protocol_id}. Hints: {truncate(step_hints, 240)}\n"
        'Schema: {"summary":"short hint","confidence":0.0,"artifacts":[{"artifact_type":"'
        f'{artifact_type}","source_step_id":"protocol","content":{{"hint":"short usable reasoning artifact"}},"confidence":0.0}}]}}\n'
        "Keep JSON under 80 words. No target answers or benchmark labels."
    )


def _json_from_text(text: str) -> dict:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?|```$", "", stripped, flags=re.MULTILINE).strip()
    if not stripped.startswith("{"):
        match = re.search(r"\{.*\}", stripped, flags=re.DOTALL)
        if not match:
            raise ValueError("no JSON object")
        stripped = match.group(0)
    payload = json.loads(stripped)
    if not isinstance(payload, dict):
        raise ValueError("protocol output must be a JSON object")
    return payload


def _artifacts_from_payload(state: dict, protocol: StrategyProtocol, payload: dict, step_results: Any) -> list[ProtocolArtifact]:
    artifacts = []
    raw_artifacts = payload.get("artifacts") or []
    if not isinstance(raw_artifacts, list):
        raw_artifacts = []
    for index, raw in enumerate(raw_artifacts):
        if not isinstance(raw, dict):
            continue
        artifact_type = raw.get("artifact_type")
        if artifact_type not in protocol.expected_artifact_types:
            artifact_type = protocol.expected_artifact_types[min(index, len(protocol.expected_artifact_types) - 1)]
        artifact_id = f"proto_{stable_hash({'run': state.get('run_id'), 'p': protocol.protocol_id, 'i': index, 'c': raw.get('content')})}"
        artifacts.append(ProtocolArtifact(
            artifact_id=artifact_id,
            artifact_type=artifact_type,
            content=raw.get("content") if isinstance(raw.get("content"), dict) else {"text": str(raw.get("content") or "")},
            source_protocol_id=protocol.protocol_id,
            source_step_id=str(raw.get("source_step_id") or raw.get("step_id") or f"step_{index}"),
            confidence=float(raw.get("confidence") or payload.get("confidence") or 0.0),
        ))
    return artifacts


def _failure_artifact(state: dict, protocol: StrategyProtocol, reason: str, raw_output: str) -> ProtocolArtifact:
    return ProtocolArtifact(
        artifact_id=f"proto_{stable_hash({'run': state.get('run_id'), 'p': protocol.protocol_id, 'failure': reason, 'n': len(state.get('protocol_artifacts', []))})}",
        artifact_type="StrategyFailure",
        content={"reason": reason, "raw_output": truncate(raw_output, 500)},
        source_protocol_id=protocol.protocol_id,
        source_step_id="protocol_parse",
        confidence=0.0,
    )


def _protocol_from_dict(data: dict) -> StrategyProtocol:
    from .strategy_protocols import ProtocolStep

    steps = [ProtocolStep(**step) for step in data.get("protocol_steps", [])]
    return StrategyProtocol(
        protocol_id=data["protocol_id"],
        name=data["name"],
        strategy_ids=list(data.get("strategy_ids", [])),
        domains=list(data.get("domains", [])),
        problem_type_signals=list(data.get("problem_type_signals", [])),
        max_steps=int(data.get("max_steps", len(steps))),
        protocol_steps=steps,
        expected_artifact_types=list(data.get("expected_artifact_types", [])),
        verifier_hooks=list(data.get("verifier_hooks", [])),
        token_budget=int(data.get("token_budget", 1200)),
    )
