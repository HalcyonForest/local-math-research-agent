from __future__ import annotations

from langgraph_math_research_agent.graph.candidate_selector import select_final_candidate


def _candidate(candidate_id: str, answer: str, **extra):
    return {
        "candidate_id": candidate_id,
        "text": f"Final answer: {answer}",
        "answer": answer,
        "normalized_answer": answer,
        "format_valid": True,
        "runtime_verified": False,
        "checker_status": "not_applicable",
        "attempt_index": extra.pop("attempt_index", 1),
        **extra,
    }


def test_protocol_supported_candidate_beats_unsupported_candidate():
    state = {
        "candidate_answers": [
            _candidate("a", "5", source="first_pass_llm", protocol_support_score=0.0),
            _candidate("b", "8", source="first_pass_llm", attempt_index=2, protocol_support_score=0.62),
        ]
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "b"
    assert selection["selection_basis"] == "protocol_support"


def test_checker_failure_beats_protocol_support():
    state = {
        "candidate_answers": [
            _candidate("a", "5", source="first_pass_llm"),
            _candidate("b", "8", source="first_pass_llm", attempt_index=2, protocol_support_score=0.62, checker_status="failed"),
        ],
        "conservative_candidate_selection": True,
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] != "b"


def test_selector_ignores_target_answer_field():
    state = {
        "target_answer": "999",
        "candidate_answers": [
            _candidate("a", "1", source="first_pass_llm"),
            _candidate("b", "2", source="first_pass_llm", attempt_index=2, protocol_support_score=0.62),
        ],
    }
    selection = select_final_candidate(state)
    assert "999" not in str(selection)
