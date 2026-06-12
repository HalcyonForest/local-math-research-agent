from __future__ import annotations

from .strategy_protocols import ProtocolStep, StrategyProtocol


def protocol_registry() -> list[StrategyProtocol]:
    return [
        StrategyProtocol(
            protocol_id="try_small_cases_protocol",
            name="Try Small Cases",
            strategy_ids=["try_small_cases", "small_exhaustive_enumeration", "casework", "recurrence"],
            domains=["general", "combinatorics", "number_theory", "probability"],
            problem_type_signals=["sequence_sum", "probability_enumeration", "unknown"],
            max_steps=4,
            protocol_steps=[
                ProtocolStep("identify_parameter", "Identify the changing parameter or small finite cases.", ["parameter", "cases"], "SmallCaseTable"),
                ProtocolStep("compute_cases", "Compute three to five small cases without guessing the final answer.", ["rows", "observations"], "SmallCaseTable"),
                ProtocolStep("infer_pattern", "State a tentative pattern and one extra check.", ["conjecture", "extra_check"], "PatternConjecture"),
            ],
            expected_artifact_types=["SmallCaseTable", "PatternConjecture"],
            verifier_hooks=["pattern_extra_check"],
        ),
        StrategyProtocol(
            protocol_id="modular_constraints_protocol",
            name="Modular Constraints",
            strategy_ids=["modular_arithmetic", "parity_argument", "divisibility_constraints", "digit_constraints"],
            domains=["number_theory", "prealgebra", "algebra", "general"],
            problem_type_signals=["digit_divisibility", "divisor_sum", "linear_equation"],
            max_steps=4,
            protocol_steps=[
                ProtocolStep("extract_constraints", "Extract divisibility, parity, digit, or integer constraints.", ["constraints"], "ModularConstraint"),
                ProtocolStep("choose_moduli", "Choose useful moduli and derive allowed residues.", ["moduli", "residues"], "ModularConstraint"),
                ProtocolStep("check_consistency", "Check whether the constraints are mutually consistent.", ["consistency_check"], "ModularConstraint"),
            ],
            expected_artifact_types=["ModularConstraint"],
            verifier_hooks=["residue_check"],
        ),
        StrategyProtocol(
            protocol_id="case_split_protocol",
            name="Split Into Cases",
            strategy_ids=["split_into_cases", "casework", "complement_counting", "parity_argument"],
            domains=["general", "algebra", "combinatorics", "probability", "geometry"],
            problem_type_signals=["probability_enumeration", "line_angle", "unknown"],
            max_steps=4,
            protocol_steps=[
                ProtocolStep("split_variable", "Identify the variable or condition that should define cases.", ["split_condition"], "CaseSplit"),
                ProtocolStep("list_cases", "List cases and mark why they are exhaustive.", ["cases", "exhaustiveness"], "CaseSplit"),
                ProtocolStep("summarize_cases", "Summarize solved and unresolved cases.", ["case_results", "unresolved_cases"], "CaseSplit"),
            ],
            expected_artifact_types=["CaseSplit"],
            verifier_hooks=["case_exhaustiveness"],
        ),
        StrategyProtocol(
            protocol_id="work_backwards_protocol",
            name="Work Backwards",
            strategy_ids=["work_backwards", "construct_auxiliary_object", "bounding_and_search"],
            domains=["general", "algebra", "number_theory", "geometry"],
            problem_type_signals=["digit_divisibility", "function_evaluation", "unknown"],
            max_steps=4,
            protocol_steps=[
                ProtocolStep("target_condition", "State the final condition or requested object.", ["target_condition"], "BackwardChain"),
                ProtocolStep("reverse_steps", "Reverse operations or constraints where possible.", ["reverse_chain"], "BackwardChain"),
                ProtocolStep("forward_check", "Check the derived structure forward.", ["forward_check"], "BoundaryCheck"),
            ],
            expected_artifact_types=["BackwardChain", "BoundaryCheck"],
            verifier_hooks=["forward_check"],
        ),
        StrategyProtocol(
            protocol_id="invariant_search_protocol",
            name="Invariant Search",
            strategy_ids=["invariant_search", "minimal_counterexample", "parity_argument"],
            domains=["general", "number_theory", "combinatorics"],
            problem_type_signals=["unknown", "sequence_sum"],
            max_steps=4,
            protocol_steps=[
                ProtocolStep("identify_operation", "Identify the operation, transformation, or repeated process.", ["operation"], "InvariantCandidate"),
                ProtocolStep("candidate_invariants", "List candidate invariants or monotone quantities.", ["invariants"], "InvariantCandidate"),
                ProtocolStep("test_invariants", "Test candidates on small or boundary cases.", ["tests", "surviving_invariants"], "InvariantCandidate"),
            ],
            expected_artifact_types=["InvariantCandidate"],
            verifier_hooks=["invariant_test"],
        ),
    ]


def select_protocols(
    selected_strategy_ids: list[str],
    classification: dict,
    *,
    max_protocols: int = 2,
    control: str = "relevant",
) -> list[StrategyProtocol]:
    if max_protocols <= 0:
        return []
    registry = protocol_registry()
    strategy_set = set(selected_strategy_ids or [])
    domain = str(classification.get("domain") or "unknown")
    problem_types = set(classification.get("problem_types") or [])
    features = classification.get("features") or {}
    explicit_case = _has_explicit_case_signal(problem_types, features)
    if not strategy_set and domain == "unknown" and not problem_types and not features.get("signals"):
        return []

    scored: list[tuple[int, str, StrategyProtocol]] = []
    for protocol in registry:
        score = 0
        if protocol.protocol_id == "case_split_protocol" and not explicit_case:
            scored.append((-5, protocol.protocol_id, protocol))
            continue
        if protocol.protocol_id == "try_small_cases_protocol" and problem_types & {"sequence_sum", "sequence_term", "probability_enumeration", "unknown"}:
            score += 4
        if protocol.protocol_id == "modular_constraints_protocol" and problem_types & {"digit_divisibility", "divisor_sum"}:
            score += 4
        if protocol.protocol_id == "work_backwards_protocol" and problem_types & {"digit_divisibility", "function_evaluation"}:
            score += 2
        if protocol.protocol_id == "invariant_search_protocol" and problem_types & {"sequence_sum"}:
            score += 2
        if strategy_set.intersection(protocol.strategy_ids):
            score += 5
        if domain in protocol.domains or "general" in protocol.domains:
            score += 2
        if problem_types.intersection(protocol.problem_type_signals):
            score += 3
        if control == "wrong_domain" and domain in protocol.domains and domain != "unknown":
            score -= 10
        if control == "random":
            score = stable_protocol_score(protocol.protocol_id, selected_strategy_ids)
        scored.append((score, protocol.protocol_id, protocol))

    selected = [protocol for score, _, protocol in sorted(scored, key=lambda row: (-row[0], row[1])) if score > 0]
    if not selected and (problem_types & {"sequence_sum", "sequence_term", "probability_enumeration"}):
        selected = [p for p in registry if p.protocol_id == "try_small_cases_protocol"]
    return selected[:max_protocols]


def stable_protocol_score(protocol_id: str, selected_strategy_ids: list[str]) -> int:
    text = protocol_id + "|" + ",".join(sorted(selected_strategy_ids or []))
    return sum(ord(ch) for ch in text) % 17


def _has_explicit_case_signal(problem_types: set[str], features: dict) -> bool:
    if problem_types & {"probability_enumeration"}:
        return True
    if problem_types & {"unknown"} and features.get("explicit_case_signal"):
        return True
    text_signals = set(features.get("signals") or [])
    return bool(text_signals & {"parity", "absolute_value", "piecewise", "max_min", "case"})
