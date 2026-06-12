from __future__ import annotations

from typing import Any


def build_strategy_context(cards: list[dict[str, Any]], *, max_chars: int = 2400, style: str = "standard") -> str:
    if not cards:
        return ""
    if style == "names_only":
        names = ", ".join(f"{card.get('strategy_id')}:{card.get('name')}" for card in cards)
        text = (
            "Potential strategy labels only. Do not force these labels if they are irrelevant.\n"
            f"Consider: {names}\n"
            "Solve the problem normally and output exactly: Final answer: <answer>."
        )
        return text[:max_chars]

    sections = [
        "Relevant strategy memory. Use these strategies selectively; discard irrelevant ones.",
    ]
    used = 0
    for card in cards:
        procedure_limit = 2 if style == "minimal" else 4
        question_limit = 1 if style == "minimal" else 2
        procedure = card.get("procedure", [])[:procedure_limit]
        key_questions = card.get("key_questions", [])[:question_limit]
        anti_patterns = card.get("anti_patterns", [])[:1]
        block_lines = [
            f"- {card.get('strategy_id')}: {card.get('name')} [{card.get('domain')}/{card.get('bank')}]",
            f"  Useful when: {'; '.join(card.get('when_to_use', [])[:1])}",
        ]
        if key_questions:
            block_lines.append(f"  Ask: {' | '.join(key_questions)}")
        if procedure:
            block_lines.append(f"  Procedure: {'; '.join(procedure)}")
        if anti_patterns:
            block_lines.append(f"  Avoid: {'; '.join(anti_patterns)}")
        block = "\n".join(block_lines)
        if used + len(block) > max_chars:
            break
        sections.append(block)
        used += len(block)
    sections.append(
        "Use at most one strategy if it clearly fits; otherwise ignore the strategy memory. "
        "Output exactly: Final answer: <answer>."
    )
    text = "\n".join(sections)
    return text[:max_chars]


def selected_strategy_summary(cards: list[dict[str, Any]]) -> dict[str, Any]:
    bank_counts: dict[str, int] = {}
    domain_counts: dict[str, int] = {}
    for card in cards:
        bank = str(card.get("bank") or "unknown")
        domain = str(card.get("domain") or "unknown")
        bank_counts[bank] = bank_counts.get(bank, 0) + 1
        domain_counts[domain] = domain_counts.get(domain, 0) + 1
    return {
        "selected_strategy_ids": [card.get("strategy_id") for card in cards],
        "selected_strategy_count": len(cards),
        "selected_research_paradigm_count": bank_counts.get("research_paradigms", 0),
        "selected_olympiad_technique_count": bank_counts.get("olympiad_techniques", 0),
        "selected_strategy_domains": sorted(domain_counts),
        "strategy_bank_counts": bank_counts,
        "strategy_domain_counts": domain_counts,
    }
