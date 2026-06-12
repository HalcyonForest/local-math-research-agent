from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from langgraph_math_research_agent.memory.strategy_cards import StrategyCard
from langgraph_math_research_agent.utils.text import normalize_text


DEFAULT_STRATEGY_DIR = Path(__file__).resolve().parents[3] / "data" / "strategies"


class StrategyStore:
    def __init__(self, cards: list[StrategyCard] | None = None):
        self.cards = cards or []
        self._by_id = {card.strategy_id: card for card in self.cards}
        if len(self._by_id) != len(self.cards):
            raise ValueError("duplicate strategy_id in strategy store")

    @classmethod
    def load_dir(cls, directory: str | Path = DEFAULT_STRATEGY_DIR) -> "StrategyStore":
        root = Path(directory)
        cards: list[StrategyCard] = []
        for path in sorted(root.glob("*.yaml")):
            loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or []
            if isinstance(loaded, dict):
                loaded = loaded.get("cards", [])
            if not isinstance(loaded, list):
                raise ValueError(f"{path} must contain a list or cards mapping")
            for payload in loaded:
                card = StrategyCard.from_dict(payload)
                cards.append(card)
        return cls(cards)

    def query(
        self,
        *,
        banks: list[str] | None = None,
        domains: list[str] | None = None,
        tags: list[str] | None = None,
        signals: list[str] | None = None,
    ) -> list[StrategyCard]:
        banks_set = set(banks or [])
        domains_set = set(domains or [])
        tag_set = {normalize_text(tag) for tag in tags or []}
        signal_set = {normalize_text(signal) for signal in signals or []}
        results = []
        for card in self.cards:
            if banks_set and card.bank not in banks_set:
                continue
            if domains_set and card.domain not in domains_set:
                continue
            card_tags = {normalize_text(tag) for tag in card.tags}
            card_signals = {normalize_text(signal) for signal in card.signals}
            if tag_set and not (tag_set & card_tags):
                continue
            if signal_set and not (signal_set & card_signals):
                continue
            results.append(card)
        return results

    def top_k(
        self,
        problem: str,
        classification: dict[str, Any],
        *,
        banks: list[str] | None = None,
        domains: list[str] | None = None,
        k: int = 5,
        exclude_domains: list[str] | None = None,
        random_seed: int | None = None,
        random_cards: bool = False,
        query_terms: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        candidates = self.query(banks=banks, domains=domains)
        exclude = set(exclude_domains or [])
        if exclude:
            candidates = [card for card in candidates if card.domain not in exclude]
        if random_cards:
            import random

            rng = random.Random(random_seed)
            shuffled = list(candidates)
            rng.shuffle(shuffled)
            return [card.to_dict() | {"retrieval_score": 0.0, "retrieval_reason": "seeded_random_control"} for card in shuffled[:k]]
        scored = [(self.score(card, problem, classification, query_terms=query_terms), card) for card in candidates]
        scored.sort(key=lambda item: (-item[0]["score"], item[1].strategy_id))
        return [
            card.to_dict() | {"retrieval_score": row["score"], "retrieval_reason": row["reason"]}
            for row, card in scored[:k]
            if row["score"] > 0 or card.domain == "general"
        ]

    def score(
        self,
        card: StrategyCard,
        problem: str,
        classification: dict[str, Any],
        *,
        query_terms: list[str] | None = None,
    ) -> dict[str, Any]:
        text = normalize_text(problem)
        tokens = set(re.findall(r"[a-z0-9_]+", text))
        problem_types = set(classification.get("problem_types") or [])
        domain = classification.get("domain") or "unknown"
        score = 0.0
        reasons: list[str] = []
        if card.domain == domain:
            score += 3.0
            reasons.append("domain")
        elif card.domain == "general":
            score += 1.0
            reasons.append("general")
        elif domain in {"precalculus", "intermediate_algebra"} and card.domain in {"algebra", "geometry"}:
            score += 0.6
            reasons.append("near_domain")
        tag_hits = sorted(set(card.tags) & problem_types)
        if tag_hits:
            score += 2.0 + 0.4 * len(tag_hits)
            reasons.append("problem_type:" + ",".join(tag_hits[:3]))
        signal_hits = []
        for signal in card.signals:
            normalized_signal = normalize_text(signal)
            if normalized_signal and (normalized_signal in text or normalized_signal in tokens):
                signal_hits.append(signal)
        if signal_hits:
            score += 1.0 + 0.25 * len(signal_hits)
            reasons.append("signals:" + ",".join(signal_hits[:3]))
        if card.difficulty <= 3:
            score += 0.15
        query_set = {normalize_text(term).lower() for term in query_terms or [] if term}
        if query_set:
            card_terms = {
                normalize_text(card.strategy_id).lower(),
                normalize_text(card.strategy_id.removeprefix("rp_")).lower(),
                normalize_text(card.name).lower(),
                *(normalize_text(tag).lower() for tag in card.tags),
                *(normalize_text(signal).lower() for signal in card.signals),
            }
            query_hits = sorted(query_set & card_terms)
            if query_hits:
                score += 2.5 + 0.3 * len(query_hits)
                reasons.append("query:" + ",".join(query_hits[:3]))
        return {"score": round(score, 3), "reason": ";".join(reasons) or "low_match"}

    def to_jsonable(self) -> list[dict[str, Any]]:
        return [card.to_dict() for card in self.cards]
