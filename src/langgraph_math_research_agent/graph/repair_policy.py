from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

from langgraph_math_research_agent.tools.math_tool_planner import execute_math_tool_plan
from langgraph_math_research_agent.verification.answer_extractor import normalize_answer


RepairType = Literal[
    "format_only",
    "recompute_arithmetic",
    "symbolic_canonicalization",
    "tool_guided_recompute",
    "different_strategy",
    "stop",
]


@dataclass(frozen=True)
class RepairRequest:
    repair_type: RepairType
    failed_answer: str | None
    verifier_failure_mode: str
    required_context: list[str]
    forbidden_answers: list[str]
    tool_hint: str | None
    output_contract: str
    repair_source: str

    def to_dict(self) -> dict:
        return asdict(self)


def build_repair_request(state: dict) -> dict:
    latest = (state.get("candidate_answers") or [{}])[-1]
    failed_answer = latest.get("answer")
    verifier_results = state.get("verifier_results", [])[-3:]
    failure_mode = _failure_mode(verifier_results)
    forbidden = _forbidden_answers(state, failed_answer)
    tool_result = execute_math_tool_plan(state.get("problem", ""))
    tool_hint = None
    repair_type: RepairType
    repair_source = "llm_only"
    if failure_mode == "format":
        repair_type = "format_only"
        repair_source = "format_only"
    elif tool_result.get("status") == "ok":
        repair_type = "tool_guided_recompute"
        repair_source = "tool_guided"
        tool_hint = f"Deterministic tool suggests answer={tool_result.get('answer')}; explanation={tool_result.get('explanation')}"
    elif _maybe_canonicalization(verifier_results):
        repair_type = "symbolic_canonicalization"
        repair_source = "canonicalization"
    elif len(forbidden) > 1:
        repair_type = "different_strategy"
    else:
        repair_type = "recompute_arithmetic"
    request = RepairRequest(
        repair_type=repair_type,
        failed_answer=failed_answer,
        verifier_failure_mode=failure_mode,
        required_context=["problem", "failed_answer", "verifier_feedback"],
        forbidden_answers=forbidden,
        tool_hint=tool_hint,
        output_contract="Return exactly one line: Final answer: <answer>.",
        repair_source=repair_source,
    )
    return request.to_dict()


def repair_context(problem: str, request: dict, verifier_feedback: list[dict]) -> str:
    safe_feedback = sanitize_verifier_feedback(verifier_feedback)
    failure_mode = str(request.get("verifier_failure_mode") or "")
    if failure_mode == "format":
        opening = "The previous answer failed the required answer format."
        answer_label = "Previous answer"
    elif failure_mode == "no_non_oracle_verifier_pass":
        opening = "The previous answer could not be independently verified by the runtime. Treat it as unverified and recompute carefully."
        answer_label = "Unverified previous answer"
    else:
        opening = "The previous answer needs repair or independent checking."
        answer_label = "Previous answer"
    parts = [
        opening,
        f"Problem: {problem}",
        f"Repair type: {request.get('repair_type')}",
        f"{answer_label}: {request.get('failed_answer')}",
        f"Verifier failure mode: {request.get('verifier_failure_mode')}",
    ]
    if request.get("forbidden_answers"):
        parts.append(f"Do not repeat these normalized answers: {request['forbidden_answers']}")
    if request.get("tool_hint"):
        parts.append(f"Tool guidance: {request['tool_hint']}")
    if safe_feedback:
        parts.append(f"Verifier feedback: {safe_feedback}")
    parts.append(str(request.get("output_contract") or "Return exactly one line: Final answer: <answer>."))
    return "\n".join(parts)


def sanitize_verifier_feedback(value):
    oracle_keys = {"target", "target_answer", "canonical_target", "normalized_target", "scoring"}
    if isinstance(value, list):
        return [sanitize_verifier_feedback(item) for item in value]
    if isinstance(value, dict):
        return {
            key: sanitize_verifier_feedback(item)
            for key, item in value.items()
            if key not in oracle_keys
        }
    return value


def _failure_mode(verifier_results: list[dict]) -> str:
    latest_by_type = {r.get("verifier_type"): r for r in verifier_results}
    if latest_by_type.get("format", {}).get("status") == "failed":
        return "format"
    if latest_by_type.get("numeric_or_symbolic", {}).get("status") == "failed":
        return "numeric_or_symbolic"
    if latest_by_type.get("runtime_non_oracle_gate", {}).get("status") == "failed":
        details = latest_by_type["runtime_non_oracle_gate"].get("details")
        if isinstance(details, dict):
            return str(details.get("reason") or "runtime_non_oracle_gate")
        return "runtime_non_oracle_gate"
    if latest_by_type.get("final_answer_gate", {}).get("status") == "failed":
        return "final_answer_gate"
    return "unknown"


def _forbidden_answers(state: dict, failed_answer: str | None) -> list[str]:
    answers = []
    for candidate in state.get("candidate_answers", []):
        normalized = normalize_answer(candidate.get("answer"))
        if normalized:
            answers.append(normalized)
    normalized_failed = normalize_answer(failed_answer)
    if normalized_failed:
        answers.append(normalized_failed)
    return sorted(set(answers))


def _maybe_canonicalization(verifier_results: list[dict]) -> bool:
    for result in verifier_results:
        details = result.get("details")
        if isinstance(details, dict) and details.get("equivalence_method") in {"tuple", "symbolic", "complex", "text", "unit_strip"}:
            return True
    return False
