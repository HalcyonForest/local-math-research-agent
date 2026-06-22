from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ExpertKnowledgeCard:
    card_id: str
    title: str
    domain: str
    level: str
    triggers: tuple[str, ...]
    anti_triggers: tuple[str, ...]
    procedure: tuple[str, ...]
    failure_modes: tuple[str, ...]
    source_note: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for key in ("triggers", "anti_triggers", "procedure", "failure_modes"):
            data[key] = list(data[key])
        return data


DATA_ANALYSIS_EXPERT_CARDS: tuple[ExpertKnowledgeCard, ...] = (
    ExpertKnowledgeCard(
        card_id="da_check_answer_type",
        title="Check answer type before printing",
        domain="data_analysis",
        level="basic",
        triggers=("is ", "are ", "does ", "do ", "has ", "have ", "did ", "yes/no", "boolean"),
        anti_triggers=(),
        procedure=(
            "If the question is yes/no, compute the condition directly and print True or False.",
            "Do not print the intermediate entity that made the condition true.",
            "If using an object name, compare its property to the condition before printing.",
        ),
        failure_modes=("answer_type_mismatch", "intermediate_entity_as_answer"),
        source_note="internal_curated_from_databench_failures",
    ),
    ExpertKnowledgeCard(
        card_id="da_groupby_rank_then_check_row",
        title="Group, rank, then inspect the winning row",
        domain="data_analysis",
        level="intermediate",
        triggers=("most", "least", "highest", "lowest", "largest", "smallest", "top", "bottom"),
        anti_triggers=("average", "mean"),
        procedure=(
            "Identify the grouping column and the measure/count column separately.",
            "Use groupby/value_counts, sort explicitly, and extract one scalar answer.",
            "For yes/no questions about the winner, inspect the winning row or group property before printing.",
        ),
        failure_modes=("wrong_grouping_column", "list_instead_of_scalar", "unchecked_winner_property"),
        source_note="internal_curated_from_databench_failures",
    ),
    ExpertKnowledgeCard(
        card_id="da_count_filter_exact_value",
        title="Count rows after exact value grounding",
        domain="data_analysis",
        level="basic",
        triggers=("how many", "number of", "count", "respondents", "passengers", "trips", "complaints"),
        anti_triggers=("average", "mean", "median"),
        procedure=(
            "Find the column whose values actually contain the requested category.",
            "Normalize case and whitespace before comparing strings.",
            "Count rows after the filter; do not infer extra filters not stated in the question.",
        ),
        failure_modes=("wrong_value_grounding", "unstated_filter", "case_sensitive_filter"),
        source_note="internal_curated_from_databench_failures",
    ),
    ExpertKnowledgeCard(
        card_id="da_validate_denominator",
        title="Validate denominator and missing values",
        domain="data_analysis",
        level="intermediate",
        triggers=("average", "mean", "rate", "percentage", "percent", "ratio", "per "),
        anti_triggers=(),
        procedure=(
            "State the numerator and denominator in code variable names.",
            "Drop or include missing values deliberately; do not let pandas defaults hide the denominator.",
            "Print a sanity check count before relying on an average or rate.",
        ),
        failure_modes=("wrong_denominator", "missing_value_denominator", "unit_scale_error"),
        source_note="internal_curated_best_practice",
    ),
    ExpertKnowledgeCard(
        card_id="da_numeric_threshold_filter",
        title="Parse numeric threshold literally",
        domain="data_analysis",
        level="basic",
        triggers=("above", "below", "greater than", "less than", "at least", "more than", "under"),
        anti_triggers=(),
        procedure=(
            "Locate the numeric column named by the question, not the first numeric column.",
            "Use >, >=, <, or <= according to the wording.",
            "After filtering, print the filtered row count or aggregate from that subset.",
        ),
        failure_modes=("wrong_threshold_column", "strict_vs_inclusive_operator"),
        source_note="internal_curated_from_databench_failures",
    ),
    ExpertKnowledgeCard(
        card_id="da_categorical_value_scan",
        title="Scan categorical examples before filtering",
        domain="data_analysis",
        level="basic",
        triggers=("wear", "city", "country", "borough", "agency", "segment", "region", "level", "category"),
        anti_triggers=(),
        procedure=(
            "Inspect value_counts or unique values for likely categorical columns.",
            "Match the question phrase to an observed dataset value before writing the final filter.",
            "Prefer case-insensitive exact match over substring match when the value is present exactly.",
        ),
        failure_modes=("missed_category_value", "substring_false_positive", "case_sensitive_filter"),
        source_note="internal_curated_from_databench_failures",
    ),
    ExpertKnowledgeCard(
        card_id="da_time_phrase_grounding",
        title="Ground time phrases to encoded values",
        domain="data_analysis",
        level="intermediate",
        triggers=("midnight", "noon", "hour", "time", "date", "month", "year"),
        anti_triggers=(),
        procedure=(
            "Inspect whether time is encoded as datetime string, hour number, or named category.",
            "Map midnight to 0 only if the column is an hour-of-day numeric field.",
            "Use parsed datetime only when the raw values look like dates or timestamps.",
        ),
        failure_modes=("time_encoding_mismatch", "wrong_date_column"),
        source_note="internal_curated_from_databench_failures",
    ),
    ExpertKnowledgeCard(
        card_id="da_bool_dtype_filter",
        title="Use native boolean filters",
        domain="data_analysis",
        level="basic",
        triggers=("true", "false", "yes", "no", "self-made", "survived", "flag", "is_"),
        anti_triggers=(),
        procedure=(
            "Check the dtype and sample values before filtering.",
            "If dtype is bool, compare with True or False rather than strings.",
            "If values are strings, normalize yes/no/true/false consistently.",
        ),
        failure_modes=("bool_string_mismatch", "answer_type_mismatch"),
        source_note="internal_curated_from_databench_failures",
    ),
    ExpertKnowledgeCard(
        card_id="da_scalarize_result",
        title="Return one scalar answer",
        domain="data_analysis",
        level="basic",
        triggers=("which", "what is", "what's", "who", "where"),
        anti_triggers=("list all", "find all", "all values"),
        procedure=(
            "If pandas returns an Index, Series, list, or array, choose the single requested scalar.",
            "For ties, use a deterministic first sorted result only when the task does not specify tie handling.",
            "Print the scalar value, not a Python list representation.",
        ),
        failure_modes=("list_instead_of_scalar", "format_failure"),
        source_note="internal_curated_from_databench_failures",
    ),
    ExpertKnowledgeCard(
        card_id="da_independent_query_must_differ",
        title="Make verification structurally independent",
        domain="data_analysis",
        level="advanced",
        triggers=("verify", "check", "sanity", "independent"),
        anti_triggers=(),
        procedure=(
            "Recompute the answer with a different pandas expression or an explicit Python loop.",
            "Do not copy the same filter or aggregation if the primary result is suspicious.",
            "If the two methods disagree, prefer the one with clearer grounded column/value evidence.",
        ),
        failure_modes=("correlated_verification_error", "false_multi_support"),
        source_note="internal_curated_best_practice",
    ),
)


WRONG_DOMAIN_EXPERT_CARDS: tuple[ExpertKnowledgeCard, ...] = (
    ExpertKnowledgeCard(
        card_id="math_invariant_search",
        title="Search for invariants",
        domain="abstract_reasoning",
        level="intermediate",
        triggers=("invariant", "unchanged", "operation"),
        anti_triggers=(),
        procedure=("Identify a quantity preserved by each operation.", "Use it to rule out impossible states."),
        failure_modes=("ignored_invariant",),
        source_note="wrong_domain_control",
    ),
    ExpertKnowledgeCard(
        card_id="proof_by_contradiction",
        title="Try contradiction",
        domain="abstract_reasoning",
        level="intermediate",
        triggers=("prove", "impossible", "show"),
        anti_triggers=(),
        procedure=("Assume the opposite of the claim.", "Derive an inconsistency with the constraints."),
        failure_modes=("unsupported_claim",),
        source_note="wrong_domain_control",
    ),
    ExpertKnowledgeCard(
        card_id="branch_search_small_cases",
        title="Enumerate small cases",
        domain="abstract_reasoning",
        level="basic",
        triggers=("pattern", "sequence", "recursive"),
        anti_triggers=(),
        procedure=("Construct small cases.", "Look for a recurrence or invariant.", "Then prove the pattern."),
        failure_modes=("spurious_pattern",),
        source_note="wrong_domain_control",
    ),
)


def retrieve_expert_cards(
    question: str,
    *,
    control: str = "relevant",
    max_cards: int = 2,
) -> dict[str, Any]:
    control = control or "none"
    if control == "none" or max_cards <= 0:
        return {"control": control, "cards": [], "scores": {}, "reason": "disabled"}
    if control == "wrong_domain":
        cards = _deterministic_sample(question, list(WRONG_DOMAIN_EXPERT_CARDS), max_cards)
        return {"control": control, "cards": [card.to_dict() for card in cards], "scores": {card.card_id: 0 for card in cards}, "reason": "wrong_domain_control"}
    if control == "random":
        cards = _deterministic_sample(question, list(DATA_ANALYSIS_EXPERT_CARDS), max_cards)
        return {"control": control, "cards": [card.to_dict() for card in cards], "scores": {card.card_id: 0 for card in cards}, "reason": "random_control"}

    scored = []
    scores: dict[str, int] = {}
    for card in DATA_ANALYSIS_EXPERT_CARDS:
        score = _score_card(question, card)
        scores[card.card_id] = score
        if score > 0:
            scored.append((score, card.card_id, card))
    scored.sort(key=lambda item: (-item[0], item[1]))
    cards = [item[2] for item in scored[:max_cards]]
    return {
        "control": "relevant",
        "cards": [card.to_dict() for card in cards],
        "scores": {card.card_id: scores[card.card_id] for card in cards},
        "reason": "trigger_match" if cards else "no_trigger_match",
    }


def build_expert_card_context(cards: list[dict[str, Any]], *, max_chars: int = 1100, names_only: bool = False) -> str:
    if not cards:
        return ""
    lines = [
        "EXPERT PROCEDURE CARDS",
        "Use these as compact procedural reminders, not as evidence. Verify all answers with executed code.",
    ]
    for card in cards[:3]:
        if names_only:
            lines.append(f"- {card.get('card_id')}: {card.get('title')}")
            continue
        procedure = "; ".join(str(step) for step in card.get("procedure", [])[:3])
        failures = ", ".join(str(item) for item in card.get("failure_modes", [])[:3])
        lines.append(f"- {card.get('card_id')} ({card.get('title')}): {procedure}. Prevents: {failures}.")
    text = "\n".join(lines)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 36].rstrip() + "\n... [expert cards truncated]"


def build_expert_cards_artifact(retrieval: dict[str, Any], context: str) -> dict[str, Any]:
    cards = retrieval.get("cards", [])
    return {
        "artifact_id": "expert_cards:data_analysis",
        "artifact_type": "ExpertKnowledgeCardsArtifact",
        "control": retrieval.get("control", "none"),
        "card_ids": [card.get("card_id") for card in cards],
        "card_count": len(cards),
        "context_chars": len(context or ""),
        "cards": cards,
        "reason": retrieval.get("reason"),
        "warning": "Expert cards are procedural hints only; they are not evidence.",
    }


def _score_card(question: str, card: ExpertKnowledgeCard) -> int:
    lower = f" {question.lower()} "
    stripped = question.strip().lower()
    if card.card_id == "da_check_answer_type" and not re.match(r"^(is|does|do|are|was|were|can|has|have|did)\b", stripped):
        return 0
    if any(_contains_phrase(lower, phrase) for phrase in card.anti_triggers):
        return -1
    score = 0
    for phrase in card.triggers:
        if _contains_phrase(lower, phrase):
            score += 2 if " " in phrase.strip() else 1
    return score


def _contains_phrase(text: str, phrase: str) -> bool:
    phrase = phrase.strip().lower()
    if not phrase:
        return False
    if phrase.endswith(" "):
        return phrase in text
    if re.fullmatch(r"[a-z0-9_]+", phrase):
        return bool(re.search(rf"\b{re.escape(phrase)}\b", text))
    return phrase in text


def _deterministic_sample(question: str, cards: list[ExpertKnowledgeCard], max_cards: int) -> list[ExpertKnowledgeCard]:
    if not cards:
        return []
    digest = hashlib.sha256(question.encode("utf-8")).hexdigest()
    start = int(digest[:8], 16) % len(cards)
    ordered = cards[start:] + cards[:start]
    return ordered[:max_cards]
