from __future__ import annotations

import re
from typing import Any

from langgraph_math_research_agent.verification.answer_extractor import normalize_answer
from langgraph_math_research_agent.verification.evidence import evidence_tier_rank
from langgraph_math_research_agent.verification.format_verifier import verify_answer_format


SELECTION_POLICY = "evidence_no_oracle_v1"


def select_final_candidate(state: dict) -> dict:
    candidates = [_ensure_candidate_fields(candidate, i) for i, candidate in enumerate(state.get("candidate_answers", []))]
    if not candidates:
        return {
            "selected_candidate_id": None,
            "selected_answer": None,
            "selection_policy": SELECTION_POLICY,
            "selection_basis": "no_candidate",
            "selection_confidence": 0.0,
            "selection_reason": "No candidate answers were available.",
            "candidate_scores": [],
            "selected_candidate": {},
        }

    first = candidates[0]
    latest = candidates[-1]
    first_norm = first.get("normalized_answer")
    has_repair = any(_is_repair_candidate(candidate) for candidate in candidates)
    scores = [_score_candidate(candidate, first_norm) for candidate in candidates]
    non_falsified = [candidate for candidate in candidates if candidate.get("evidence_tier") != "falsified"]

    tool_verified = [candidate for candidate in non_falsified if candidate.get("source") == "deterministic_tool" and candidate.get("runtime_verified")]
    if tool_verified:
        selected = tool_verified[-1]
        return _selection(selected, candidates, scores, "deterministic_tool", 0.98, "Selected trusted deterministic tool candidate.")

    evidence_verified = [
        candidate
        for candidate in non_falsified
        if float(candidate.get("evidence_score") or 0.0) >= 0.85
        and candidate.get("checker_status") == "passed"
    ]
    if evidence_verified:
        selected = max(evidence_verified, key=lambda c: (float(c.get("evidence_score") or 0.0), int(c.get("attempt_index") or 0)))
        return _selection(selected, candidates, scores, "evidence_score", 0.95, "Selected candidate with target-free checker evidence above threshold.")

    tier_supported = [
        candidate
        for candidate in non_falsified
        if evidence_tier_rank(candidate.get("evidence_tier")) >= evidence_tier_rank("finite_support")
    ]
    if tier_supported:
        selected = max(tier_supported, key=lambda c: (evidence_tier_rank(c.get("evidence_tier")), float(c.get("evidence_score") or 0.0), int(c.get("attempt_index") or 0)))
        return _selection(selected, candidates, scores, "evidence_tier", 0.9, "Selected non-falsified candidate with strongest target-free evidence tier.")

    runtime_verified = [candidate for candidate in non_falsified if candidate.get("runtime_verified")]
    if runtime_verified:
        selected = runtime_verified[-1]
        return _selection(selected, candidates, scores, "runtime_verified", 0.92, "Selected candidate that passed a target-free runtime verifier.")

    protocol_supported = [
        candidate
        for candidate in non_falsified
        if float(candidate.get("protocol_support_score") or 0.0) >= 0.55
        and not _checker_failed(candidate)
    ]
    if protocol_supported:
        selected = max(protocol_supported, key=lambda c: (float(c.get("protocol_support_score") or 0.0), int(c.get("attempt_index") or 0)))
        return _selection(selected, candidates, scores, "protocol_support", 0.72, "Selected candidate supported by target-free strategy protocol artifacts.")

    format_repairs = [
        candidate
        for candidate in candidates[1:]
        if _is_repair_candidate(candidate)
        and candidate.get("format_valid")
        and candidate.get("normalized_answer")
        and candidate.get("normalized_answer") == first_norm
        and not _checker_failed(candidate)
    ]
    if format_repairs:
        selected = format_repairs[-1]
        return _selection(selected, candidates, scores, "format_repair", 0.78, "Selected repair candidate because it preserved the normalized answer with valid format.")

    majority = _majority_candidates(candidates)
    if majority:
        selected = max(majority, key=lambda c: (float(c.get("evidence_score") or 0.0), int(c.get("attempt_index") or 0)))
        return _selection(selected, candidates, scores, "majority_agreement", 0.76, "Selected answer supported by multiple candidates without checker failure.")

    valid = [candidate for candidate in candidates if candidate.get("format_valid")]
    if not valid:
        return _selection(latest, candidates, scores, "all_invalid_latest_default", 0.2, "No candidate had valid answer format; selected the latest candidate.")

    unsupported_changed_repair = (
        has_repair
        and _is_repair_candidate(latest)
        and latest.get("format_valid")
        and latest.get("normalized_answer")
        and first_norm
        and latest.get("normalized_answer") != first_norm
        and not latest.get("runtime_verified")
        and latest.get("source") != "deterministic_tool"
    )
    if unsupported_changed_repair and _checker_failed(latest):
        first_valid = next((candidate for candidate in candidates if candidate.get("format_valid") and not _checker_failed(candidate)), None)
        if first_valid:
            return _selection(first_valid, candidates, scores, "first_candidate_default", 0.64, "Kept earlier valid candidate because latest repair failed target-free checker evidence.")

    if unsupported_changed_repair and state.get("conservative_candidate_selection"):
        first_valid = next((candidate for candidate in candidates if candidate.get("format_valid") and not _checker_failed(candidate)), None)
        if first_valid:
            return _selection(first_valid, candidates, scores, "first_candidate_default", 0.66, "Conservative selection kept earlier valid candidate because repair changed the answer without independent evidence.")

    if unsupported_changed_repair and _is_textual_answer(first.get("answer"), latest.get("answer")) and first.get("format_valid"):
        return _selection(first, candidates, scores, "first_candidate_default", 0.56, "Kept first textual candidate because repair changed the answer without independent evidence.")

    if unsupported_changed_repair:
        return _selection(latest, candidates, scores, "latest_valid_default", 0.58, "Selected latest valid repair candidate, but marked unsupported_changed_answer for audit.")

    selected_score = max(scores, key=lambda row: (row["score"], row["attempt_index"]))
    selected = next(candidate for candidate in candidates if candidate["candidate_id"] == selected_score["candidate_id"])
    return _selection(selected, candidates, scores, "ambiguous", selected_score["score"], "Selected highest-scoring no-oracle candidate.")


def annotate_candidates_for_selection(candidates: list[dict], selection: dict) -> list[dict]:
    score_by_id = {row.get("candidate_id"): row for row in selection.get("candidate_scores", [])}
    selected_id = selection.get("selected_candidate_id")
    annotated = []
    for candidate in candidates:
        row = dict(candidate)
        score = score_by_id.get(row.get("candidate_id"), {})
        row["selection_score"] = score.get("score")
        row["selection_flags"] = score.get("flags", [])
        row["selection_reason"] = selection.get("selection_reason") if row.get("candidate_id") == selected_id else None
        row["selected"] = row.get("candidate_id") == selected_id
        annotated.append(row)
    return annotated


def _ensure_candidate_fields(candidate: dict, index: int) -> dict:
    row = dict(candidate)
    text = str(row.get("text") or "")
    answer = row.get("answer")
    if answer is None and text:
        answer = verify_answer_format(text).get("answer")
    fmt = verify_answer_format(text or f"Final answer: {answer}")
    row.setdefault("answer", answer)
    row.setdefault("normalized_answer", normalize_answer(answer))
    row.setdefault("attempt_index", index + 1)
    row.setdefault("source", "deterministic_tool" if row.get("source_tool_call_id") else "first_pass_llm")
    row.setdefault("format_valid", fmt.get("status") == "passed")
    row.setdefault("runtime_verified", False)
    row.setdefault("runtime_verifier_summary", None)
    row.setdefault("evidence_score", 0.0)
    row.setdefault("checker_status", "not_applicable")
    row.setdefault("checker_results", {})
    row.setdefault("passed_obligations", [])
    row.setdefault("failed_obligations", [])
    row.setdefault("runtime_verified_by", [])
    row.setdefault("used_protocol_ids", [])
    row.setdefault("used_strategy_ids", [])
    row.setdefault("used_protocol_artifact_ids", [])
    row.setdefault("protocol_support_score", 0.0)
    row.setdefault("protocol_support_summary", None)
    row.setdefault("evidence_tier", "unverified")
    row.setdefault("supporting_artifact_ids", [])
    row.setdefault("contradicting_artifact_ids", [])
    row.setdefault("open_obligations", [])
    row.setdefault("used_pattern_artifact_ids", [])
    row.setdefault("selection_score", None)
    row.setdefault("selection_flags", [])
    row.setdefault("selection_reason", None)
    return row


def _score_candidate(candidate: dict, first_norm: str | None) -> dict:
    flags = []
    score = 0.0
    if candidate.get("format_valid"):
        score += 0.35
    else:
        score -= 0.6
        flags.append("invalid_format")
    if candidate.get("runtime_verified"):
        score += 0.45
    evidence_score = float(candidate.get("evidence_score") or 0.0)
    tier = candidate.get("evidence_tier") or "unverified"
    if tier == "falsified":
        score -= 1.0
        flags.append("falsified")
    elif evidence_tier_rank(tier) >= evidence_tier_rank("finite_support"):
        score += 0.18 * evidence_tier_rank(tier)
        flags.append(f"evidence_tier:{tier}")
    if evidence_score >= 0.85 and candidate.get("checker_status") == "passed":
        score += 0.5 * evidence_score
        flags.append("checker_evidence_passed")
    elif evidence_score > 0:
        score += 0.2 * evidence_score
        flags.append("partial_checker_evidence")
    if _checker_failed(candidate):
        score -= 0.55
        flags.append("checker_evidence_failed")
    if candidate.get("source") == "deterministic_tool":
        score += 0.35
    protocol_score = float(candidate.get("protocol_support_score") or 0.0)
    if protocol_score >= 0.55:
        score += 0.22 * protocol_score
        flags.append("protocol_supported")
    elif protocol_score > 0:
        score += 0.08 * protocol_score
        flags.append("weak_protocol_support")
    if _is_repair_candidate(candidate):
        if candidate.get("normalized_answer") == first_norm:
            score += 0.15
            flags.append("same_normalized_answer_as_first")
        elif candidate.get("format_valid") and not candidate.get("runtime_verified"):
            score += 0.08
            flags.append("unsupported_changed_answer")
    if candidate.get("source") == "first_pass_llm":
        score += 0.1
    return {
        "candidate_id": candidate.get("candidate_id"),
        "answer": candidate.get("answer"),
        "normalized_answer": candidate.get("normalized_answer"),
        "source": candidate.get("source"),
        "attempt_index": candidate.get("attempt_index"),
        "score": round(max(0.0, min(1.0, score)), 3),
        "flags": flags,
        "evidence_score": round(evidence_score, 3),
        "checker_status": candidate.get("checker_status"),
        "runtime_verified_by": candidate.get("runtime_verified_by", []),
        "protocol_support_score": round(protocol_score, 3),
        "protocol_support_summary": candidate.get("protocol_support_summary"),
        "evidence_tier": candidate.get("evidence_tier"),
        "supporting_artifact_ids": candidate.get("supporting_artifact_ids", []),
        "contradicting_artifact_ids": candidate.get("contradicting_artifact_ids", []),
    }


def _selection(selected: dict, candidates: list[dict], scores: list[dict], basis: str, confidence: float, reason: str) -> dict:
    selected_id = selected.get("candidate_id")
    selected_score = next((row["score"] for row in scores if row.get("candidate_id") == selected_id), confidence)
    return {
        "selected_candidate_id": selected_id,
        "selected_answer": selected.get("answer"),
        "selection_policy": SELECTION_POLICY,
        "selection_basis": basis,
        "selection_confidence": round(float(min(confidence, max(confidence, selected_score))), 3),
        "selection_reason": reason,
        "candidate_scores": scores,
        "selected_candidate": selected,
        "selected_evidence_score": selected.get("evidence_score", 0.0),
        "selected_runtime_verified_by": selected.get("runtime_verified_by", []),
        "evidence_summary": {
            "selected_checker_status": selected.get("checker_status"),
            "selected_passed_obligations": selected.get("passed_obligations", []),
            "selected_failed_obligations": selected.get("failed_obligations", []),
            "selected_protocol_support_score": selected.get("protocol_support_score", 0.0),
            "selected_protocol_support_summary": selected.get("protocol_support_summary"),
            "selected_evidence_tier": selected.get("evidence_tier"),
            "selected_supporting_artifact_ids": selected.get("supporting_artifact_ids", []),
            "selected_contradicting_artifact_ids": selected.get("contradicting_artifact_ids", []),
        },
        "selected_protocol_support_score": selected.get("protocol_support_score", 0.0),
        "selected_protocol_support_summary": selected.get("protocol_support_summary"),
        "selected_evidence_tier": selected.get("evidence_tier"),
        "selected_supporting_artifact_ids": selected.get("supporting_artifact_ids", []),
        "selected_contradicting_artifact_ids": selected.get("contradicting_artifact_ids", []),
    }


def _is_repair_candidate(candidate: dict) -> bool:
    return str(candidate.get("source") or "") in {"repair_llm", "critic_repair_llm"}


def _checker_failed(candidate: dict) -> bool:
    return candidate.get("checker_status") == "failed" or bool(candidate.get("failed_obligations"))


def _majority_candidates(candidates: list[dict]) -> list[dict]:
    by_norm: dict[str, list[dict]] = {}
    for candidate in candidates:
        norm = candidate.get("normalized_answer")
        if norm and candidate.get("format_valid") and not _checker_failed(candidate):
            by_norm.setdefault(norm, []).append(candidate)
    groups = [group for group in by_norm.values() if len(group) >= 2]
    if not groups:
        return []
    groups.sort(key=lambda group: (len(group), max(float(c.get("evidence_score") or 0.0) for c in group)), reverse=True)
    return groups[0]


def _is_textual_answer(*answers: Any) -> bool:
    for answer in answers:
        text = str(answer or "").strip()
        if not text:
            continue
        cleaned = re.sub(r"\\text\{([^{}]+)\}", r"\1", text).strip()
        if re.fullmatch(r"[A-Za-z][A-Za-z .'-]*", cleaned):
            return True
    return False
