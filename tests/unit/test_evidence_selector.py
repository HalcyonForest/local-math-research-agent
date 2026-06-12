from __future__ import annotations

import json

from langgraph_math_research_agent.graph.candidate_selector import select_final_candidate


def test_evidence_candidate_beats_unsupported_latest_repair():
    state = {
        "candidate_answers": [
            _candidate("first", "2", "first_pass_llm", evidence_score=0.9, checker_status="passed", runtime_verified=True),
            _candidate("repair", "1", "repair_llm"),
        ]
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "first"
    assert selection["selection_basis"] == "evidence_score"


def test_wrong_repair_with_failed_obligation_is_not_selected():
    state = {
        "candidate_answers": [
            _candidate("first", "3", "first_pass_llm"),
            _candidate("repair", "2", "repair_llm", evidence_score=0.0, checker_status="failed", failed_obligations=["polynomial_degree"]),
        ]
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "first"
    assert selection["selection_basis"] == "first_candidate_default"


def test_evidence_verified_repair_can_overwrite_first():
    state = {
        "candidate_answers": [
            _candidate("first", "600", "first_pass_llm", checker_status="failed", failed_obligations=["minimality"]),
            _candidate("repair", "2220", "repair_llm", evidence_score=0.98, checker_status="passed", runtime_verified=True),
        ]
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "repair"
    assert selection["selection_basis"] == "evidence_score"


def test_textual_unsupported_repair_still_does_not_overwrite_first():
    state = {
        "candidate_answers": [
            _candidate("first", "Evelyn", "first_pass_llm"),
            _candidate("repair", "Angela", "repair_llm"),
        ]
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "first"


def test_selector_never_uses_target_answer():
    state = {
        "target_answer": "999999",
        "candidate_answers": [
            _candidate("first", "1", "first_pass_llm"),
            _candidate("repair", "2", "repair_llm"),
        ],
    }
    selection = select_final_candidate(state)
    assert selection["selected_answer"] != "999999"
    assert "999999" not in json.dumps(selection, default=str)


def _candidate(
    candidate_id: str,
    answer: str,
    source: str,
    *,
    evidence_score: float = 0.0,
    checker_status: str = "not_applicable",
    runtime_verified: bool = False,
    failed_obligations: list[str] | None = None,
) -> dict:
    return {
        "candidate_id": candidate_id,
        "text": f"Final answer: {answer}",
        "answer": answer,
        "normalized_answer": answer.replace(" ", ""),
        "source": source,
        "attempt_index": 1 if candidate_id == "first" else 2,
        "format_valid": True,
        "runtime_verified": runtime_verified,
        "evidence_score": evidence_score,
        "checker_status": checker_status,
        "failed_obligations": failed_obligations or [],
        "runtime_verified_by": ["checker"] if runtime_verified else [],
    }
