from __future__ import annotations

from langgraph_math_research_agent.utils.timing import utc_now_iso

from .answer_extractor import extract_answer
from .equivalence import equivalent_with_details
from .format_verifier import verify_answer_format
from .numeric_verifier import numeric_equivalent
from .symbolic_verifier import symbolic_equivalent


def verify_candidate(candidate_text: str, target_answer: str | None, target_artifact_id: str | None = None) -> list[dict]:
    results: list[dict] = []
    fmt = verify_answer_format(candidate_text)
    answer = fmt["answer"]
    results.append(_result("format", target_artifact_id, fmt["status"], fmt["details"]))
    if target_answer is None:
        results.append(_result("final_answer_gate", target_artifact_id, "not_applicable", "no target available"))
        return results
    equivalence = equivalent_with_details(answer, target_answer)
    numeric = numeric_equivalent(answer, target_answer)
    symbolic = symbolic_equivalent(answer, target_answer)
    exact = str(answer).strip() == str(target_answer).strip()
    status = "passed" if equivalence.equivalent else "failed"
    details = {
        "extracted_answer": answer,
        "target": target_answer,
        "numeric": numeric,
        "symbolic": symbolic,
        "exact": exact,
        "canonical_prediction": equivalence.canonical_prediction,
        "canonical_target": equivalence.canonical_target,
        "equivalence_method": equivalence.method,
    }
    results.append(_result("numeric_or_symbolic", target_artifact_id, status, details))
    results.append(_result("final_answer_gate", target_artifact_id, "passed" if status == "passed" and fmt["status"] == "passed" else "failed", details))
    return results


def verify_candidate_runtime(candidate_text: str, target_artifact_id: str | None = None, *, trusted_tool: bool = False) -> list[dict]:
    """Target-free runtime gate used inside the LangGraph workflow.

    This deliberately does not compare against the dataset target. Gold-answer
    equivalence is reserved for post-hoc scoring in the evaluation runner.
    """
    results: list[dict] = []
    fmt = verify_answer_format(candidate_text)
    results.append(_result("format", target_artifact_id, fmt["status"], fmt["details"]))
    if fmt["status"] != "passed":
        status = "failed"
        details = {"reason": "format_failed", "extracted_answer": fmt.get("answer")}
    elif trusted_tool:
        status = "passed"
        details = {"reason": "trusted_deterministic_tool", "extracted_answer": fmt.get("answer")}
    else:
        status = "failed"
        details = {"reason": "no_non_oracle_verifier_pass", "extracted_answer": fmt.get("answer")}
    results.append(_result("runtime_non_oracle_gate", target_artifact_id, status, details))
    return results


def final_gate_passed(results: list[dict]) -> bool:
    required = [r for r in results if r.get("verifier_type") in {"format", "numeric_or_symbolic", "final_answer_gate"}]
    return bool(required) and all(r.get("status") in {"passed", "not_applicable"} for r in required[-3:])


def runtime_gate_passed(results: list[dict]) -> bool:
    required = [r for r in results if r.get("verifier_type") in {"format", "runtime_non_oracle_gate"}]
    return bool(required) and all(r.get("status") == "passed" for r in required[-2:])


def _result(verifier_type: str, artifact_id: str | None, status: str, details) -> dict:
    return {
        "verifier_id": f"ver_{len(str(details))}_{verifier_type}",
        "verifier_type": verifier_type,
        "target_artifact_id": artifact_id,
        "status": status,
        "details": details,
        "tool_call_id": None,
        "created_at": utc_now_iso(),
    }


def extracted_final_answer(candidate_text: str) -> str | None:
    return extract_answer(candidate_text)
