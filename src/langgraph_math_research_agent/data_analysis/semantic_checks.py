from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


CRITICAL_FLAGS = {
    "answer_type_mismatch",
    "case_sensitive_categorical_match",
    "unicode_or_punctuation_value_mismatch",
    "mean_fillna_zero",
    "rounded_mean",
    "label_sort_after_value_counts",
    "unsupported_extra_filter",
    "midnight_24_convention",
    "family_relation_overfilter",
    "boolean_intermediate_answer",
    "negated_boolean_statement",
    "mean_extra_filter_without_question_filter",
}

FRAGILE_WORDS = (
    "how many",
    " all ",
    " any ",
    "count",
    "average",
    "mean",
    "most",
    "least",
    "common",
    "midnight",
    "noon",
    "above",
    "below",
    "greater than",
    "less than",
    "without",
    "with no",
    "there are no",
    "no ",
)


@dataclass(frozen=True)
class SemanticRiskReport:
    flags: list[str]
    severity: str
    reasons: list[str]
    fragile_question: bool

    @property
    def critical(self) -> bool:
        return any(flag in CRITICAL_FLAGS for flag in self.flags)

    def to_dict(self) -> dict[str, Any]:
        return {
            "flags": self.flags,
            "severity": self.severity,
            "reasons": self.reasons,
            "fragile_question": self.fragile_question,
            "critical": self.critical,
        }


def build_semantic_risk_report(
    *,
    question: str,
    expected_answer_type: str,
    primary_code: str | None,
    primary_result: dict[str, Any],
    verification_code: str | None = None,
    verification_result: dict[str, Any] | None = None,
    evidence_basis: str | None = None,
    correlated_verification_risk: bool = False,
    data_artifacts: list[dict[str, Any]] | None = None,
    enable_polarity_flag: bool = False,
    enable_mean_denominator_guard: bool = False,
) -> SemanticRiskReport:
    lower_question = question.lower()
    code_blob = "\n".join(item for item in [primary_code or "", verification_code or ""] if item)
    lower_code = code_blob.lower()
    verification_result = verification_result or {}
    flags: list[str] = []
    reasons: list[str] = []

    fragile = any(word in lower_question for word in FRAGILE_WORDS) or bool(re.search(r"\b(all|any)\b", lower_question))

    def add(flag: str, reason: str) -> None:
        if flag not in flags:
            flags.append(flag)
            reasons.append(reason)

    if evidence_basis == "answer_type_mismatch":
        add("answer_type_mismatch", "Selected runtime evidence has the wrong expected answer type.")

    if expected_answer_type == "boolean" and not _is_boolean_text(primary_result.get("answer")):
        add("boolean_intermediate_answer", "Boolean question produced a non-boolean intermediate answer.")

    if correlated_verification_risk or evidence_basis == "correlated_verification_agreement":
        add("correlated_verification", "Primary and verification code appear to share fragile grounding.")

    if expected_answer_type == "boolean" and _looks_like_negated_boolean_statement(lower_question):
        add("negated_boolean_statement", "Boolean statement is phrased as a negated universal/existence claim.")

    if enable_polarity_flag and _looks_polarity_sensitive(lower_question):
        add("polarity_sensitive_question", "Question contains polarity-sensitive wording such as negation, any/all, or threshold direction.")

    if fragile and verification_result.get("status") not in {"passed"}:
        add("verification_failed_on_fragile_question", "Verification failed or did not run on a fragile question.")

    if re.search(r"\.fillna\s*\(\s*0", lower_code) and any(word in lower_question for word in ("average", "mean")):
        add("mean_fillna_zero", "Mean/average question uses fillna(0), which can bias the denominator.")

    if any(word in lower_question for word in ("average", "mean")) and (
        re.search(r"\bround\s*\(", lower_code) or re.search(r"\bint\s*\([^)]*mean", lower_code)
    ):
        add("rounded_mean", "Mean/average question rounds or casts the result before final output.")

    if enable_mean_denominator_guard and _looks_like_unrequested_mean_filter(lower_question, lower_code):
        add("mean_extra_filter_without_question_filter", "Mean/average code appears to filter rows although the question does not request a filtered denominator.")

    if "value_counts" in lower_code and "sort_index" in lower_code:
        add("label_sort_after_value_counts", "Code sorts labels after value_counts, which can select by label instead of frequency.")

    if "rank" not in lower_question and re.search(r"\brank\b\s*(?:<=|<|==)", lower_code):
        add("unsupported_extra_filter", "Code filters by rank although the question does not ask for a rank filter.")

    if (
        ("siblings" in lower_question or "spouses" in lower_question)
        and "parents" not in lower_question
        and "children" not in lower_question
        and re.search(r"parents?_?children|parents\s*children", lower_code)
    ):
        add("family_relation_overfilter", "Code adds a parents/children filter not requested by the family-relation question.")

    if "midnight" in lower_question and re.search(r"(?:==|=)\s*24\b", lower_code):
        add("midnight_24_convention", "Question says midnight but code checks hour 24; most timestamp encodings use hour 0.")

    case_or_punctuation_flags = _categorical_literal_mismatch_flags(code_blob, data_artifacts or [])
    for flag, reason in case_or_punctuation_flags:
        add(flag, reason)

    severity = _severity(flags)
    return SemanticRiskReport(flags=flags, severity=severity, reasons=reasons, fragile_question=fragile)


def should_run_simple_alternate(report: SemanticRiskReport | dict[str, Any], evidence_basis: str | None) -> bool:
    flags = report.flags if isinstance(report, SemanticRiskReport) else list(report.get("flags", []))
    fragile = report.fragile_question if isinstance(report, SemanticRiskReport) else bool(report.get("fragile_question"))
    if any(flag in CRITICAL_FLAGS for flag in flags):
        return True
    if evidence_basis in {"answer_type_mismatch", "correlated_verification_agreement", "llm_or_failed_code"}:
        return True
    if evidence_basis == "executed_primary_code" and fragile:
        return True
    return False


def _severity(flags: list[str]) -> str:
    if any(flag in CRITICAL_FLAGS for flag in flags):
        return "critical"
    if any(flag in {"correlated_verification", "verification_failed_on_fragile_question"} for flag in flags):
        return "medium"
    if flags:
        return "low"
    return "none"


def _is_boolean_text(value: Any) -> bool:
    return str(value).strip().lower() in {"true", "false", "yes", "no", "y", "n"}


def _looks_like_negated_boolean_statement(lower_question: str) -> bool:
    stripped = lower_question.strip()
    if stripped.startswith(("no ", "there are no ", "there were no ")):
        return True
    return bool(re.search(r"\bno\b.+\b(greater than|more than|less than|below|above|has|have|resulted|recorded)\b", stripped))


def _looks_polarity_sensitive(lower_question: str) -> bool:
    return bool(
        re.search(
            r"\b(no|not|without|any|all|less than|greater than|more than|at least|at most|below|above|under|over)\b",
            lower_question,
        )
    )


def _looks_like_unrequested_mean_filter(lower_question: str, lower_code: str) -> bool:
    if not any(word in lower_question for word in ("average", "mean")):
        return False
    has_filter_code = bool(
        (
            re.search(r"(==|!=|>|<|\.isin|\.str\.contains)", lower_code)
            and (re.search(r"\bdf\s*\[", lower_code) or ".loc[" in lower_code or ".query(" in lower_code)
        )
    )
    if not has_filter_code:
        return False
    requested_filter = bool(
        re.search(
            r"\b(for|where|with|without|among|whose|that|who|which|only|over|under|above|below|greater than|less than|at least|at most|in|from)\b",
            lower_question,
        )
    )
    return not requested_filter


def _categorical_literal_mismatch_flags(code: str, artifacts: list[dict[str, Any]]) -> list[tuple[str, str]]:
    literals = _code_string_literals(code)
    if not literals:
        return []
    observed = _observed_categorical_values(artifacts)
    flags: list[tuple[str, str]] = []
    for literal in literals:
        if len(literal) < 2 or literal.lower() in {"final answer", "true", "false"}:
            continue
        for value in observed:
            if literal == value:
                continue
            if literal.casefold() == value.casefold():
                flags.append(
                    (
                        "case_sensitive_categorical_match",
                        f"Code literal {literal!r} differs only by case from observed value {value!r}.",
                    )
                )
                break
            if _alnum_normalize(literal) and _alnum_normalize(literal) == _alnum_normalize(value):
                flags.append(
                    (
                        "unicode_or_punctuation_value_mismatch",
                        f"Code literal {literal!r} differs only by punctuation/unicode normalization from observed value {value!r}.",
                    )
                )
                break
    return flags


def _code_string_literals(code: str) -> set[str]:
    return {
        item.strip()
        for item in re.findall(r"""["']([^"'\n]{2,120})["']""", code or "")
        if item.strip()
    }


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


def _alnum_normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.casefold())
