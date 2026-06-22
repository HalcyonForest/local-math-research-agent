from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any


HIGH_RISK_FLAGS = {
    "zero_row_filter_agreement",
    "null_answer_multisupport_risk",
    "suspicious_missingness_count",
    "unique_wrong_level_risk",
    "rank_granularity_risk",
    "boolean_polarity_risk",
    "aggregate_zero_or_extreme_risk",
}


@dataclass(frozen=True)
class MultiSupportAuditReport:
    applicable: bool
    risk_level: str
    flags: list[str]
    reasons: list[str]
    demote_multi_support: bool
    trigger_repair: bool
    audit_confidence: float
    inspected_evidence_basis: str

    @property
    def high_risk(self) -> bool:
        return self.risk_level in {"high", "critical"}

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_multisupport_audit_report(
    *,
    question: str,
    expected_answer_type: str,
    primary_code: str | None,
    verification_code: str | None,
    final_answer: Any,
    semantic_risk_report: dict[str, Any] | None = None,
    compiler_selection: dict[str, Any] | None = None,
    beam_selection: dict[str, Any] | None = None,
    data_artifacts: list[dict[str, Any]] | None = None,
    enable_null_answer_risk: bool = False,
) -> MultiSupportAuditReport:
    """Detect target-free false-agreement risk in apparently strong evidence.

    This audit deliberately avoids target answers, task ids, scorer output, and benchmark
    metadata. It only inspects question text, generated code, runtime answer, existing
    semantic-risk flags, compiler/beam selection metadata, and target-free data artifacts.
    """

    semantic_risk_report = semantic_risk_report or {}
    compiler_selection = compiler_selection or {}
    beam_selection = beam_selection or {}
    artifacts = data_artifacts or []
    inspected_basis = str(
        beam_selection.get("selection_basis")
        or beam_selection.get("runtime_basis")
        or semantic_risk_report.get("evidence_basis")
        or "unknown"
    )
    code_pair = _CodePair(primary_code or "", verification_code or "")
    lower_question = question.lower()
    flags: list[str] = []
    reasons: list[str] = []

    def add(flag: str, reason: str) -> None:
        if flag not in flags:
            flags.append(flag)
            reasons.append(reason)

    if code_pair.same_shape:
        add("same_code_shape_agreement", "Primary and verification code share the same grounding/operation shape.")

    ungrounded_values = _question_values_not_used_in_code(question, code_pair.blob, artifacts)
    if ungrounded_values:
        add(
            "question_value_not_grounded",
            f"Question mentions data values not used in the selected code: {ungrounded_values[:4]}.",
        )

    if _looks_zero_or_false(final_answer) and _looks_filter_question(lower_question) and _has_filter(code_pair.blob):
        add(
            "zero_row_filter_agreement",
            "Filter/count/boolean question produced a zero/false answer from filtered code, a common false-agreement pattern.",
        )

    if _looks_missingness_question(lower_question) and not _has_any(code_pair.blob, ("isna", "isnull", "notna", "notnull")):
        add("suspicious_missingness_count", "Missingness/validity question did not use pandas missingness operations.")

    if _looks_unique_question(lower_question) and not _has_any(code_pair.blob, ("nunique", "drop_duplicates")):
        add("unique_wrong_level_risk", "Unique/distinct question did not use nunique/drop_duplicates.")

    if _looks_rank_question(lower_question) and not _has_any(
        code_pair.blob,
        ("value_counts", "groupby", "sort_values", "idxmax", "idxmin", "nlargest", "nsmallest", ".max", ".min", "max(", "min("),
    ):
        add("rank_granularity_risk", "Rank/common/extreme question did not use a clear grouping/ranking operation.")

    if expected_answer_type == "boolean" and _looks_polarity_sensitive(lower_question):
        if not _has_explicit_boolean_condition(code_pair.blob):
            add("boolean_polarity_risk", "Polarity-sensitive boolean question lacks an explicit condition check.")

    if _looks_aggregate_extreme_question(lower_question) and _looks_zero_or_none(final_answer):
        add("aggregate_zero_or_extreme_risk", "Aggregate/extreme question returned zero/empty, which needs stronger grounding.")

    if (
        enable_null_answer_risk
        and expected_answer_type != "boolean"
        and _looks_null_like_answer(final_answer)
        and _looks_null_suspicious_question(lower_question)
    ):
        add(
            "null_answer_multisupport_risk",
            "Strong-support answer is null-like for a non-boolean lookup/rank/aggregate question.",
        )

    for flag in semantic_risk_report.get("flags", []) or []:
        if flag in {
            "correlated_verification",
            "verification_failed_on_fragile_question",
            "mean_fillna_zero",
            "rounded_mean",
            "label_sort_after_value_counts",
            "midnight_24_convention",
            "boolean_intermediate_answer",
            "mean_extra_filter_without_question_filter",
        }:
            add(flag, f"Existing semantic risk flag propagated into multi-support audit: {flag}.")

    if compiler_selection.get("selected") and compiler_selection.get("answer") not in {None, ""}:
        compiler_answer = str(compiler_selection.get("answer")).strip()
        if final_answer not in {None, ""} and compiler_answer and compiler_answer.casefold() != str(final_answer).strip().casefold():
            add("compiler_disagrees_with_multisupport", "Compiler selected a type-valid answer that differs from final multi-support answer.")

    risk_level = _risk_level(flags, expected_answer_type=expected_answer_type)
    demote = risk_level in {"high", "critical"}
    return MultiSupportAuditReport(
        applicable=True,
        risk_level=risk_level,
        flags=flags,
        reasons=reasons,
        demote_multi_support=demote,
        trigger_repair=demote,
        audit_confidence=_audit_confidence(flags, risk_level),
        inspected_evidence_basis=inspected_basis,
    )


def should_trigger_multisupport_repair(report: MultiSupportAuditReport | dict[str, Any]) -> bool:
    if isinstance(report, MultiSupportAuditReport):
        return report.trigger_repair
    return bool(report.get("trigger_repair"))


class _CodePair:
    def __init__(self, primary: str, verification: str):
        self.primary = primary or ""
        self.verification = verification or ""
        self.blob = "\n".join(item for item in (self.primary, self.verification) if item)
        self.same_shape = self._same_shape()

    def _same_shape(self) -> bool:
        if not self.primary or not self.verification:
            return False
        primary_sig = _code_signature(self.primary)
        verification_sig = _code_signature(self.verification)
        if primary_sig == verification_sig and any(primary_sig.values()):
            return True
        primary_items = _signature_items(primary_sig)
        verification_items = _signature_items(verification_sig)
        if not primary_items or not verification_items:
            return False
        overlap = len(primary_items & verification_items) / max(1, len(primary_items | verification_items))
        return overlap >= 0.8 and len(primary_items | verification_items) >= 3


def _code_signature(code: str) -> dict[str, tuple[str, ...]]:
    lower = code.lower()
    return {
        "columns": tuple(sorted(_code_columns(code))),
        "literals": tuple(sorted(_code_string_literals(code))),
        "operations": tuple(
            item
            for item in (
                "isna",
                "isnull",
                "notna",
                "notnull",
                "nunique",
                "drop_duplicates",
                "value_counts",
                "groupby",
                "sort_values",
                "idxmax",
                "idxmin",
                "mean",
                "sum",
                "max",
                "min",
                "any",
                "all",
                "shape",
                "len",
            )
            if item in lower
        ),
        "comparisons": tuple(sorted(set(re.findall(r"(==|!=|>=|<=|>|<|\.isin|\.contains)", lower)))),
    }


def _signature_items(signature: dict[str, tuple[str, ...]]) -> set[str]:
    return {f"{key}:{value}" for key, values in signature.items() for value in values}


def _code_columns(code: str) -> set[str]:
    columns = set(re.findall(r"""\[\s*["']([^"'\]]+)["']\s*\]""", code or ""))
    columns.update(re.findall(r"""groupby\s*\(\s*["']([^"']+)["']""", code or ""))
    columns.update(re.findall(r"""sort_values\s*\(\s*["']([^"']+)["']""", code or ""))
    return {item.strip() for item in columns if item.strip()}


def _code_string_literals(code: str) -> set[str]:
    literals = set(re.findall(r"""["']([^"'\n]{2,120})["']""", code or ""))
    return {
        item.strip()
        for item in literals
        if item.strip()
        and item.strip().lower()
        not in {"final answer", "true", "false", "yes", "no", "nan", "none", "null"}
    }


def _question_values_not_used_in_code(question: str, code: str, artifacts: list[dict[str, Any]]) -> list[str]:
    question_norm = _norm(question)
    code_norm = _norm(code)
    values: list[str] = []
    for value in _observed_categorical_values(artifacts):
        value_norm = _norm(value)
        if len(value_norm) < 3:
            continue
        if value_norm in question_norm and value_norm not in code_norm:
            values.append(value)
    for phrase in ("midnight", "noon"):
        if phrase in question_norm and phrase not in code_norm:
            values.append(phrase)
    return sorted(set(values))[:8]


def _observed_categorical_values(artifacts: list[dict[str, Any]]) -> set[str]:
    values: set[str] = set()
    for artifact in artifacts:
        if artifact.get("artifact_type") == "DatasetSchemaArtifact":
            for row in artifact.get("sample_rows", []) or []:
                values.update(str(value).strip() for value in row.values() if str(value).strip())
        if artifact.get("artifact_type") == "ColumnStatsArtifact":
            for stats in (artifact.get("stats") or {}).values():
                if stats.get("type") == "categorical":
                    values.update(str(value).strip() for value in stats.get("examples", []) if str(value).strip())
    return values


def _looks_filter_question(lower_question: str) -> bool:
    return bool(
        re.search(
            r"\b(how many|count|number of|are there|is there|any|with|without|where|whose|which|that|at midnight|at noon)\b",
            lower_question,
        )
    )


def _has_filter(code: str) -> bool:
    lower = (code or "").lower()
    return bool(re.search(r"(==|!=|>=|<=|>|<|\.isin|\.str\.contains|\.query\()", lower))


def _looks_zero_or_false(answer: Any) -> bool:
    text = str(answer).strip().lower()
    return text in {"0", "0.0", "false", "no", "none", "nan", ""}


def _looks_zero_or_none(answer: Any) -> bool:
    text = str(answer).strip().lower()
    return text in {"0", "0.0", "none", "nan", ""}


def _looks_null_like_answer(answer: Any) -> bool:
    if answer is None:
        return True
    text = str(answer).strip().lower()
    return text in {"", "none", "nan", "null", "na", "n/a", "<na>", "[]", "{}"}


def _looks_null_suspicious_question(lower_question: str) -> bool:
    return bool(
        _looks_rank_question(lower_question)
        or _looks_aggregate_extreme_question(lower_question)
        or _looks_unique_question(lower_question)
        or _looks_missingness_question(lower_question)
        or re.search(
            r"\b(what is|what's|which|who|where|how many|how much|count|number of|total|average|mean|most common|least common)\b",
            lower_question,
        )
    )


def _looks_missingness_question(lower_question: str) -> bool:
    return bool(re.search(r"\b(missing|null|nan|valid|invalid|not specified|unspecified|without specified)\b", lower_question))


def _looks_unique_question(lower_question: str) -> bool:
    return bool(re.search(r"\b(unique|distinct|different)\b", lower_question))


def _looks_rank_question(lower_question: str) -> bool:
    return bool(
        re.search(
            r"\b(most common|least common|most frequent|least frequent|most|least|highest|lowest|largest|smallest|best|worst|maximum|minimum|max|min)\b",
            lower_question,
        )
    )


def _looks_polarity_sensitive(lower_question: str) -> bool:
    return bool(
        re.search(
            r"\b(no|not|without|any|all|less than|greater than|more than|at least|at most|below|above|under|over)\b",
            lower_question,
        )
    )


def _has_explicit_boolean_condition(code: str) -> bool:
    lower = (code or "").lower()
    return bool(re.search(r"(==|!=|>=|<=|>|<|\.any\(|\.all\(|\bsum\(|\blen\(|\.shape)", lower))


def _looks_aggregate_extreme_question(lower_question: str) -> bool:
    return bool(re.search(r"\b(mean|average|sum|total|highest|lowest|largest|smallest|maximum|minimum|max|min)\b", lower_question))


def _has_any(code: str, needles: tuple[str, ...]) -> bool:
    lower = (code or "").lower()
    return any(needle in lower for needle in needles)


def _risk_level(flags: list[str], *, expected_answer_type: str) -> str:
    flag_set = set(flags)
    high_flags = flag_set & HIGH_RISK_FLAGS
    if expected_answer_type == "boolean":
        high_flags.discard("zero_row_filter_agreement")
    high_count = len(high_flags)
    compiler_disagreement_with_known_risk = (
        "compiler_disagrees_with_multisupport" in flag_set
        and bool(flag_set & {"correlated_verification", "rounded_mean", "verification_failed_on_fragile_question"})
    )
    if high_count >= 2 or any(
        flag in {"mean_fillna_zero", "midnight_24_convention", "boolean_intermediate_answer", "null_answer_multisupport_risk"}
        for flag in flags
    ):
        return "critical"
    if high_count == 1 or compiler_disagreement_with_known_risk:
        return "high"
    if any(flag in {"correlated_verification", "verification_failed_on_fragile_question", "compiler_disagrees_with_multisupport"} for flag in flags):
        return "medium"
    if flags:
        return "low"
    return "none"


def _audit_confidence(flags: list[str], risk_level: str) -> float:
    base = {"none": 0.0, "low": 0.35, "medium": 0.55, "high": 0.72, "critical": 0.88}[risk_level]
    return min(0.98, base + 0.03 * max(0, len(flags) - 1))


def _norm(value: Any) -> str:
    return " ".join(token for token in re.split(r"[^a-z0-9]+", str(value).lower()) if token)
