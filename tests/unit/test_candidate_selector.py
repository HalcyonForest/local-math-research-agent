from __future__ import annotations

import json

from langgraph_math_research_agent.graph.candidate_selector import select_final_candidate


def test_selector_picks_runtime_verified_tool_over_llm():
    state = {
        "target_answer": "999999",
        "candidate_answers": [
            _candidate("a", "5", "first_pass_llm"),
            _candidate("tool", "4", "deterministic_tool", runtime_verified=True, source_tool_call_id="tool_0"),
        ],
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "tool"
    assert selection["selection_basis"] == "deterministic_tool"
    json.dumps(selection)


def test_selector_keeps_first_text_candidate_when_unsupported_repair_changes_answer():
    state = {
        "target_answer": "999999",
        "candidate_answers": [
            _candidate("first", "Evelyn", "first_pass_llm"),
            _candidate("repair", "Angela", "repair_llm"),
        ],
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "first"
    assert selection["selection_basis"] == "first_candidate_default"


def test_selector_picks_format_repair_when_normalized_answer_is_same():
    state = {
        "candidate_answers": [
            _candidate("first", "4", "first_pass_llm"),
            _candidate("repair", "4", "repair_llm"),
        ],
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "repair"
    assert selection["selection_basis"] == "format_repair"


def test_selector_picks_repair_when_first_format_invalid():
    state = {
        "candidate_answers": [
            _candidate("first", None, "first_pass_llm", text="No final answer here", format_valid=False),
            _candidate("repair", "4", "repair_llm"),
        ],
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "repair"


def test_selector_marks_unsupported_numeric_repair_change():
    state = {
        "candidate_answers": [
            _candidate("first", "1", "first_pass_llm"),
            _candidate("repair", "16", "repair_llm"),
        ],
    }
    selection = select_final_candidate(state)
    repair_score = next(row for row in selection["candidate_scores"] if row["candidate_id"] == "repair")
    assert "unsupported_changed_answer" in repair_score["flags"]
    assert selection["selected_candidate_id"] == "repair"


def test_selector_ignores_poison_target():
    state = {
        "target_answer": "4",
        "candidate_answers": [
            _candidate("first", "111", "first_pass_llm"),
            _candidate("repair", "222", "repair_llm"),
        ],
    }
    selection = select_final_candidate(state)
    assert selection["selected_answer"] != "4"


def test_selector_does_not_pick_falsified_candidate_when_alternative_exists():
    state = {
        "candidate_answers": [
            _candidate("first", "5", "first_pass_llm"),
            {**_candidate("bad", "6", "first_pass_llm"), "evidence_tier": "falsified", "contradicting_artifact_ids": ["cex"]},
        ],
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "first"


def test_selector_prefers_finite_support_over_unverified():
    state = {
        "candidate_answers": [
            _candidate("first", "5", "first_pass_llm"),
            {**_candidate("supported", "6", "first_pass_llm"), "evidence_tier": "finite_support", "supporting_artifact_ids": ["pat"]},
        ],
    }
    selection = select_final_candidate(state)
    assert selection["selected_candidate_id"] == "supported"
    assert selection["selection_basis"] == "evidence_tier"


def _candidate(
    candidate_id: str,
    answer: str | None,
    source: str,
    *,
    text: str | None = None,
    format_valid: bool = True,
    runtime_verified: bool = False,
    source_tool_call_id: str | None = None,
) -> dict:
    return {
        "candidate_id": candidate_id,
        "text": text if text is not None else f"Final answer: {answer}",
        "answer": answer,
        "source": source,
        "attempt_index": 1 if candidate_id == "first" else 2,
        "format_valid": format_valid,
        "runtime_verified": runtime_verified,
        "source_tool_call_id": source_tool_call_id,
    }
