from __future__ import annotations

import ast
import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class StepValidationReport:
    step_validation_passed: bool
    failed_steps: list[str] = field(default_factory=list)
    warnings: list[dict[str, Any]] = field(default_factory=list)
    critical: bool = False
    required_operation_passed: bool = True
    filter_row_count: int | None = None
    step_outputs_present: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def extract_step_outputs(stdout: str | None) -> dict[str, Any]:
    if not stdout:
        return {}
    for line in stdout.splitlines():
        if "STEP_OUTPUTS_JSON:" not in line:
            continue
        payload = line.split("STEP_OUTPUTS_JSON:", 1)[1].strip()
        try:
            parsed = json.loads(payload)
        except Exception:
            try:
                parsed = ast.literal_eval(payload)
            except Exception:
                return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def validate_step_outputs(
    question: str,
    step_plan: dict[str, Any],
    grounding_probe: dict[str, Any],
    code: str | None,
    execution_result: dict[str, Any],
) -> StepValidationReport:
    stdout = execution_result.get("stdout", "")
    step_outputs = extract_step_outputs(stdout)
    failed: list[str] = []
    warnings: list[dict[str, Any]] = []
    lower_question = question.lower()
    lower_code = (code or "").lower()
    step_outputs_present = bool(step_outputs)

    if not step_outputs_present:
        warnings.append({"type": "missing_step_outputs"})
        failed.append("scalarize_answer")

    known_columns = _known_columns(grounding_probe)
    grounded_columns = [str(item) for item in _as_list(step_outputs.get("grounded_columns"))]
    missing_columns = [column for column in grounded_columns if column not in known_columns]
    if missing_columns:
        failed.append("ground_columns")
        warnings.append({"type": "unknown_grounded_column", "columns": missing_columns})

    known_values = _known_values(grounding_probe)
    grounded_values = [str(item) for item in _as_list(step_outputs.get("grounded_values"))]
    missing_values = [
        value for value in grounded_values if _norm(value) not in known_values and _norm(value) not in {"", "none", "absent"}
    ]
    if missing_values:
        failed.append("ground_values")
        warnings.append({"type": "ungrounded_value", "values": missing_values})

    filter_row_count = _to_int(step_outputs.get("filter_row_count"))
    if filter_row_count is None:
        filter_row_count = _first_probe_filter_count(grounding_probe)
    if filter_row_count == 0 and not _question_allows_empty_filter(lower_question):
        failed.append("filter_rows")
        warnings.append({"type": "zero_row_filter", "filter_row_count": filter_row_count})

    required_operations = [str(item) for item in step_plan.get("required_operations", [])]
    operation_used = str(step_outputs.get("operation_used") or "")
    required_operation_passed = _required_operation_passed(required_operations, lower_code, operation_used.lower())
    if not required_operation_passed:
        failed.append("aggregate_or_rank")
        warnings.append({"type": "operation_mismatch", "required_operations": required_operations})

    if any(word in lower_question for word in ("unique", "distinct", "different")) and not _contains_any(
        lower_code, ("nunique", "drop_duplicates")
    ):
        failed.append("aggregate_or_rank")
        warnings.append({"type": "unique_without_nunique_or_drop_duplicates"})
    if any(word in lower_question for word in ("missing", "null", "nan", "valid", "invalid", "not specified", "unspecified")) and not _contains_any(
        lower_code, ("isna", "isnull", "notna", "notnull")
    ):
        failed.append("filter_rows")
        warnings.append({"type": "missingness_without_null_check"})
    if any(word in lower_question for word in ("mean", "average", "avg")):
        if ".mean(" not in lower_code and " mean(" not in lower_code:
            failed.append("aggregate_or_rank")
            warnings.append({"type": "mean_without_mean_operation"})
        if re.search(r"\.fillna\s*\(\s*0", lower_code):
            failed.append("aggregate_or_rank")
            warnings.append({"type": "mean_fillna_zero"})
    if any(word in lower_question for word in ("most common", "least common", "highest", "lowest", "largest", "smallest", "best", "worst")) and not _contains_any(
        lower_code, ("value_counts", "groupby", "sort_values", "idxmax", "idxmin", "nlargest", "nsmallest")
    ):
        failed.append("aggregate_or_rank")
        warnings.append({"type": "rank_without_groupby_or_sort"})

    answer = execution_result.get("answer")
    if not _scalar_like_answer(answer):
        failed.append("scalarize_answer")
        warnings.append({"type": "non_scalar_final_answer", "answer": answer})
    if _is_boolean_question(lower_question) and str(answer).strip().lower() not in {"true", "false", "yes", "no", "y", "n"}:
        failed.append("scalarize_answer")
        warnings.append({"type": "boolean_non_boolean_final_answer", "answer": answer})

    failed_unique = list(dict.fromkeys(failed))
    critical = bool(failed_unique)
    return StepValidationReport(
        step_validation_passed=not critical,
        failed_steps=failed_unique,
        warnings=warnings,
        critical=critical,
        required_operation_passed=required_operation_passed,
        filter_row_count=filter_row_count,
        step_outputs_present=step_outputs_present,
    )


def _known_columns(probe: dict[str, Any]) -> set[str]:
    columns = {str(item.get("column")) for item in probe.get("resolved_columns", []) if item.get("column")}
    for item in probe.get("candidate_filters", []):
        if item.get("column"):
            columns.add(str(item.get("column")))
    return columns


def _known_values(probe: dict[str, Any]) -> set[str]:
    values = {_norm(item.get("value")) for item in probe.get("resolved_values", []) if item.get("value") is not None}
    for item in probe.get("candidate_filters", []):
        if item.get("value") is not None:
            values.add(_norm(item.get("value")))
    return values


def _first_probe_filter_count(probe: dict[str, Any]) -> int | None:
    filters = probe.get("candidate_filters", [])
    if not filters:
        return None
    return _to_int(filters[0].get("matched_row_count"))


def _required_operation_passed(required_operations: list[str], lower_code: str, operation_used: str) -> bool:
    if not required_operations:
        return True
    aliases = {
        "drop_duplicates": ("drop_duplicates",),
        "nunique": ("nunique",),
        "isna": ("isna", "isnull"),
        "isnull": ("isna", "isnull"),
        "notna": ("notna", "notnull"),
        "notnull": ("notna", "notnull"),
        "mean": (".mean(", " mean(", "operation_used:mean"),
        "value_counts": ("value_counts",),
        "groupby": ("groupby",),
        "sort_values": ("sort_values",),
        "idxmax": ("idxmax", "nlargest"),
        "idxmin": ("idxmin", "nsmallest"),
        "any": (".any(", " any("),
        "all": (".all(", " all("),
        "sum": (".sum(", " sum("),
        "len": ("len(",),
        "shape": (".shape",),
        ">": (">",),
        "<": ("<",),
        ">=": (">=",),
        "<=": ("<=",),
    }
    haystack = f"{lower_code}\noperation_used:{operation_used}"
    return any(any(token in haystack for token in aliases.get(op, (op,))) for op in required_operations)


def _question_allows_empty_filter(lower_question: str) -> bool:
    return bool(re.search(r"\b(no|none|without|missing|not specified|unspecified|zero)\b", lower_question))


def _contains_any(text: str, needles: tuple[str, ...]) -> bool:
    return any(needle in text for needle in needles)


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, (tuple, set)):
        return list(value)
    return [value]


def _to_int(value: Any) -> int | None:
    try:
        if value is None or value == "":
            return None
        return int(value)
    except Exception:
        return None


def _scalar_like_answer(answer: Any) -> bool:
    if answer in {None, ""}:
        return False
    if isinstance(answer, (list, tuple, dict, set)):
        return False
    text = str(answer).strip()
    return bool(text) and "\n" not in text and len(text) <= 300


def _is_boolean_question(lower: str) -> bool:
    return bool(re.match(r"\s*(is|are|was|were|does|do|did|can|has|have|had)\b", lower))


def _norm(value: Any) -> str:
    return " ".join(token for token in re.split(r"[^a-z0-9]+", str(value).lower()) if token)
