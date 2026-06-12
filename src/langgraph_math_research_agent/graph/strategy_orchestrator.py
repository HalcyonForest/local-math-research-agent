from __future__ import annotations

from typing import Any


DOMAIN_ALIASES = {
    "complex": "precalculus",
    "text_graph": "geometry",
    "unknown": "general",
}

WRONG_DOMAIN = {
    "algebra": "geometry",
    "intermediate_algebra": "geometry",
    "number_theory": "probability",
    "geometry": "number_theory",
    "precalculus": "number_theory",
    "probability": "algebra",
    "combinatorics": "algebra",
    "general": "number_theory",
    "unknown": "geometry",
}


def strategy_orchestrator(
    problem: str,
    classification: dict[str, Any],
    *,
    tool_plan_status: str | None = None,
    previous_failures: list[dict] | None = None,
    budget: dict | None = None,
    enabled_banks: list[str] | None = None,
    control: str = "relevant",
    max_strategy_cards: int = 5,
    selection_profile: str = "standard",
) -> dict[str, Any]:
    domain = str(classification.get("domain") or "unknown")
    canonical_domain = DOMAIN_ALIASES.get(domain, domain)
    problem_types = list(classification.get("problem_types") or [])
    high_conf_tool = tool_plan_status == "ok"
    failures = previous_failures or []

    banks = enabled_banks or ["research_paradigms", "olympiad_techniques"]
    if selection_profile in {"strict", "minimal"}:
        max_strategy_cards = min(max_strategy_cards, 1 if canonical_domain in {"unknown", "general"} else 2)
    if banks == ["research_paradigms"]:
        count = min(2, max_strategy_cards)
        if selection_profile == "strict":
            count = min(1, count)
        mix = {"research_paradigms": count, "olympiad_techniques": 0}
    elif banks == ["olympiad_techniques"]:
        mix = {"research_paradigms": 0, "olympiad_techniques": min(1 if selection_profile == "strict" else 3, max_strategy_cards)}
    else:
        if high_conf_tool and not failures:
            mix = {"research_paradigms": 0, "olympiad_techniques": 0}
        else:
            research_count = min(1 if selection_profile == "strict" else 2, max_strategy_cards)
            technique_count = min(0 if selection_profile in {"strict", "minimal"} else 1, max(0, max_strategy_cards - research_count))
            mix = {"research_paradigms": research_count, "olympiad_techniques": technique_count}

    preferred_domains = _preferred_domains(canonical_domain, problem_types, problem)

    avoid: list[str] = []
    if control == "wrong_domain":
        wrong = WRONG_DOMAIN.get(canonical_domain, "geometry")
        preferred_domains = ["general", wrong] if "research_paradigms" in banks else [wrong]
        avoid = [canonical_domain]
    elif control == "random":
        preferred_domains = []

    retrieval_queries = _dedupe([canonical_domain, *_priority_queries(problem, problem_types), *_problem_signals(problem)])
    desired_total = min(max_strategy_cards, mix["research_paradigms"] + mix["olympiad_techniques"])
    return {
        "selected_memory_banks": banks,
        "retrieval_queries": retrieval_queries,
        "desired_strategy_mix": mix,
        "preferred_domains": preferred_domains,
        "avoid": avoid,
        "reason": _reason(control, canonical_domain, high_conf_tool, failures),
        "max_strategy_cards": desired_total,
        "control": control,
        "selection_profile": selection_profile,
    }


def _preferred_domains(domain: str, problem_types: list[str], problem: str) -> list[str]:
    lower = problem.lower()
    domains = ["general", domain]
    if domain in {"algebra", "precalculus", "intermediate_algebra"}:
        domains.extend(["intermediate_algebra", "precalculus", "algebra"])
    if domain == "geometry" and any(token in lower for token in ["coordinate", "line", "distance", "slope"]):
        domains.extend(["precalculus", "algebra"])
    if domain == "geometry":
        domains.append("geometry")
    if domain in {"number_theory", "combinatorics", "probability"}:
        domains.append(domain)
    if "digit_divisibility" in problem_types or "modular_arithmetic" in problem_types:
        domains.extend(["number_theory", "general"])
    if "sequence_sum" in problem_types or "sequence_term" in problem_types:
        domains.extend(["general", "algebra"])
    return _dedupe(domains)


def _priority_queries(problem: str, problem_types: list[str]) -> list[str]:
    lower = problem.lower()
    queries = list(problem_types)
    if any(token in lower for token in ["sequence", "pattern", "recursive", "nth"]):
        queries.extend(["try_small_cases", "sequence_sum", "pattern"])
    if any(token in lower for token in ["divisible", "remainder", "mod", "digit", "integer"]):
        queries.extend(["modular_arithmetic", "divisibility_constraints", "parity_argument"])
    if any(token in lower for token in ["least", "greatest", "minimum", "maximum", "smallest", "largest"]):
        queries.extend(["work_backwards", "extremal_principle", "boundary_cases"])
    if any(token in lower for token in ["operation", "move", "replace", "game", "always"]):
        queries.extend(["invariant_search", "parity_argument"])
    if any(token in lower for token in ["ratio", "sum", "product", "symmetric"]):
        queries.extend(["reparameterize", "equivalent_formulation"])
    if any(token in lower for token in ["prove", "show", "condition"]):
        queries.extend(["equivalent_formulation", "boundary_cases"])
    if any(token in lower for token in ["angle", "circle", "triangle", "line"]):
        queries.extend(["geometry", "auxiliary_object"])
    return queries


def _problem_signals(problem: str) -> list[str]:
    lower = problem.lower()
    signals = []
    for token in [
        "least",
        "greatest",
        "divisible",
        "digits",
        "angle",
        "circle",
        "triangle",
        "probability",
        "expected",
        "roots",
        "polynomial",
        "sequence",
        "function",
        "parity",
        "absolute value",
        "invariant",
        "operation",
    ]:
        if token in lower:
            signals.append(token)
    return signals


def _reason(control: str, domain: str, high_conf_tool: bool, failures: list[dict]) -> str:
    if control == "random":
        return "Seeded random strategy-card control."
    if control == "wrong_domain":
        return "Wrong-domain strategy-card control."
    if high_conf_tool and not failures:
        return f"High-confidence tool exists; retrieve a small strategy set for {domain}."
    if failures:
        return f"Previous attempts failed; retrieve broader strategy support for {domain}."
    return f"Retrieve relevant research paradigms and olympiad techniques for {domain}."


def _dedupe(items: list[str]) -> list[str]:
    seen = set()
    out = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out
