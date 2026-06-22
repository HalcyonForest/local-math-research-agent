from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from langgraph_math_research_agent.data_analysis.code_runner import run_python_code
from langgraph_math_research_agent.data_analysis.scoring import data_answers_equivalent


@dataclass(frozen=True)
class QueryFilter:
    column: str
    op: str
    value: str | int | float | bool
    source: str


@dataclass(frozen=True)
class QueryCandidate:
    candidate_id: str
    intent: str
    file_path: str
    target_column: str | None = None
    groupby_column: str | None = None
    aggregation: str | None = None
    return_property_column: str | None = None
    filters: list[QueryFilter] = field(default_factory=list)
    confidence: float = 0.0
    grounding: dict[str, Any] = field(default_factory=dict)
    code: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["filters"] = [asdict(item) for item in self.filters]
        return data


@dataclass(frozen=True)
class QueryExecutionResult:
    candidate_id: str
    intent: str
    status: str
    answer: str | None
    stdout: str = ""
    stderr: str = ""
    returncode: int | None = None
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CompilerSelection:
    selected: bool
    answer: str | None
    basis: str
    confidence: float
    selected_candidate_ids: list[str]
    rejected_candidate_ids: list[str]
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compile_query_candidates(
    question: str,
    data_files: list[Path],
    artifacts: list[dict[str, Any]],
    max_candidates: int = 5,
) -> list[QueryCandidate]:
    del artifacts  # Current compiler reads CSVs directly and remains target-free.
    candidates: list[QueryCandidate] = []
    for file_path in data_files:
        try:
            df = pd.read_csv(file_path)
        except Exception:
            continue
        for candidate in _compile_for_frame(question, file_path, df):
            candidates.append(candidate)
    candidates.sort(key=lambda item: (-item.confidence, item.candidate_id))
    return candidates[:max_candidates]


def execute_query_candidate(candidate: QueryCandidate, timeout_sec: int = 10, cwd: str | Path | None = None) -> QueryExecutionResult:
    result = run_python_code(candidate.code, timeout_sec=timeout_sec, cwd=cwd)
    return QueryExecutionResult(
        candidate_id=candidate.candidate_id,
        intent=candidate.intent,
        status=str(result.get("status") or "failed"),
        answer=result.get("answer"),
        stdout=result.get("stdout", ""),
        stderr=result.get("stderr", ""),
        returncode=result.get("returncode"),
        confidence=candidate.confidence,
    )


def select_compiler_evidence(
    results: list[QueryExecutionResult],
    expected_answer_type: str,
    *,
    conflict_margin: bool = False,
    margin: float = 0.08,
    boolean_forced: bool = False,
) -> CompilerSelection:
    valid = [
        result
        for result in results
        if result.status == "passed" and _answer_type_valid(result.answer, expected_answer_type, boolean_forced=boolean_forced)
    ]
    invalid_ids = [result.candidate_id for result in results if result not in valid]
    if not valid:
        return CompilerSelection(False, None, "no_valid_candidate", 0.0, [], invalid_ids, "No executed compiler candidate produced a valid answer.")

    groups: list[list[QueryExecutionResult]] = []
    for result in valid:
        for group in groups:
            if data_answers_equivalent(result.answer, group[0].answer):
                group.append(result)
                break
        else:
            groups.append([result])
    groups.sort(key=lambda group: (-len(group), -max(item.confidence for item in group), str(group[0].answer)))
    best_group = groups[0]
    best = max(best_group, key=lambda item: item.confidence)
    if conflict_margin and len(groups) > 1 and not _compiler_group_has_clear_margin(groups, margin):
        best_confidence = max(item.confidence for item in best_group)
        return CompilerSelection(
            False,
            None,
            "conflict_margin_abstain",
            best_confidence,
            [],
            [item.candidate_id for item in valid] + invalid_ids,
            "Top compiler answer group was not clearly stronger than the next group.",
        )
    threshold = _intent_min_confidence(best.intent)
    if len(best_group) >= 2 and best.confidence >= max(0.68, threshold - 0.04):
        confidence = min(0.95, max(item.confidence for item in best_group) + 0.12)
        return CompilerSelection(
            True,
            best.answer,
            "compiler_candidate_agreement",
            confidence,
            [item.candidate_id for item in best_group],
            [item.candidate_id for group in groups[1:] for item in group] + invalid_ids,
            "Multiple compiler candidates agreed.",
        )
    if best.confidence >= threshold:
        return CompilerSelection(
            True,
            best.answer,
            "compiler_high_confidence",
            best.confidence,
            [best.candidate_id],
            [item.candidate_id for item in valid if item.candidate_id != best.candidate_id] + invalid_ids,
            "Single high-confidence compiler candidate selected.",
        )
    return CompilerSelection(
        False,
        None,
        "low_confidence",
        best.confidence,
        [],
        [item.candidate_id for item in results],
        "Compiler candidates were below confidence threshold.",
    )


def _intent_min_confidence(intent: str) -> float:
    if intent == "exists":
        return 0.72
    if intent == "count_filter":
        return 0.66
    if intent in {"all_condition", "any_condition", "more_than_comparison", "winner_property_exists", "aggregate_threshold_check"}:
        return 0.7
    if intent in {"argmax", "argmin", "most_common", "least_common"}:
        return 0.66
    return 0.64


def _compile_for_frame(question: str, file_path: Path, df: pd.DataFrame) -> list[QueryCandidate]:
    lower = question.lower()
    columns = list(df.columns)
    numeric_columns = [column for column in columns if _is_numeric_series(df[column])]
    boolean_columns = [column for column in columns if str(df[column].dtype) == "bool"]
    categorical_columns = [column for column in columns if column not in numeric_columns or column in boolean_columns]
    filters = _detect_filters(question, df, numeric_columns, categorical_columns)
    candidates: list[QueryCandidate] = []

    op = _operation_from_question(lower)
    aggregate_threshold = _detect_aggregate_threshold(question, numeric_columns)
    if op == "aggregate_threshold_check" and aggregate_threshold:
        target, aggregation, comparator, threshold, score = aggregate_threshold
        candidates.append(
            _candidate(
                file_path,
                "aggregate_threshold_check",
                target_column=target,
                aggregation=aggregation,
                filters=filters,
                confidence=0.62 + score + (0.08 if filters else 0.0),
                grounding={"aggregation": aggregation, "comparator": comparator, "threshold": threshold},
            )
        )

    comparison = _detect_more_than_comparison(question, df, categorical_columns)
    if op == "more_than_comparison" and comparison:
        groupby, left, right, score = comparison
        candidates.append(
            _candidate(
                file_path,
                "more_than_comparison",
                groupby_column=groupby,
                filters=filters,
                confidence=0.66 + score,
                grounding={"left_value": left, "right_value": right},
            )
        )

    if op in {"all_condition", "any_condition"} and filters:
        candidates.append(
            _candidate(
                file_path,
                op,
                filters=filters,
                confidence=0.64 + min(0.18, 0.06 * len(filters)),
                grounding={"filter_count": len(filters)},
            )
        )

    if op in {"sum", "mean", "min", "max"}:
        target, score = _best_column(question, numeric_columns, prefer_numeric=True)
        if target:
            confidence = 0.45 + score + (0.08 if not filters else 0.13) + (0.15 if len(numeric_columns) == 1 else 0.0)
            candidates.append(_candidate(file_path, op, target_column=target, filters=filters, confidence=confidence, grounding={"target_score": score}))

    if op in {"count_filter", "exists"} or (filters and op not in {"all_condition", "any_condition", "aggregate_threshold_check", "more_than_comparison"}):
        confidence = 0.42 + (0.25 if filters else 0.0)
        if op == "exists" or _is_boolean_question(lower):
            candidates.append(_candidate(file_path, "exists", filters=filters, confidence=confidence + 0.08, grounding={"filter_count": len(filters)}))
        else:
            candidates.append(_candidate(file_path, "count_filter", filters=filters, confidence=confidence, grounding={"filter_count": len(filters)}))

    if "unique" in lower or "distinct" in lower or "different" in lower:
        target, score = _best_column(question, categorical_columns)
        if target:
            candidates.append(_candidate(file_path, "unique_count", target_column=target, filters=filters, confidence=0.55 + score, grounding={"target_score": score}))

    if op in {"most_common", "least_common"}:
        groupby, score = _best_column(question, categorical_columns)
        if groupby:
            candidates.append(_candidate(file_path, op, groupby_column=groupby, filters=filters, confidence=0.52 + score, grounding={"groupby_score": score}))

    if op in {"argmax", "argmin"}:
        target, target_score = _best_column(question, numeric_columns, prefer_numeric=True)
        groupby, groupby_score = _best_groupby_column(question, categorical_columns, target)
        aggregation = "mean" if any(word in lower for word in ("average", "mean")) else ("sum" if "total" in lower or "sum" in lower else "count")
        if groupby and (target or aggregation == "count"):
            candidates.append(
                _candidate(
                    file_path,
                    op,
                    target_column=target,
                    groupby_column=groupby,
                    aggregation=aggregation,
                    filters=filters,
                    confidence=0.48 + groupby_score + (target_score if target else 0.08),
                    grounding={"target_score": target_score, "groupby_score": groupby_score, "aggregation": aggregation},
                )
            )

    winner = _compile_boolean_winner_property(question, file_path, df, categorical_columns)
    if winner:
        candidates.append(winner)

    return [candidate for candidate in candidates if candidate.confidence >= 0.45]


def _candidate(
    file_path: Path,
    intent: str,
    *,
    target_column: str | None = None,
    groupby_column: str | None = None,
    aggregation: str | None = None,
    return_property_column: str | None = None,
    filters: list[QueryFilter] | None = None,
    confidence: float,
    grounding: dict[str, Any],
) -> QueryCandidate:
    filters = filters or []
    candidate_id = "compiler:" + ":".join(part for part in [file_path.stem, intent, target_column, groupby_column, aggregation] if part)
    candidate = QueryCandidate(
        candidate_id=candidate_id,
        intent=intent,
        file_path=str(file_path),
        target_column=target_column,
        groupby_column=groupby_column,
        aggregation=aggregation,
        return_property_column=return_property_column,
        filters=filters,
        confidence=round(min(0.96, confidence), 3),
        grounding=grounding,
    )
    return QueryCandidate(**{**candidate.to_dict(), "filters": filters, "code": _build_code(candidate)})


def _build_code(candidate: QueryCandidate) -> str:
    file_name = Path(candidate.file_path).name
    filter_specs = [asdict(item) for item in candidate.filters]
    return f"""import pandas as pd

df = pd.read_csv({file_name!r})

def _norm(value):
    return str(value).strip().lower()

mask = pd.Series([True] * len(df), index=df.index)
for spec in {filter_specs!r}:
    column = spec["column"]
    op = spec["op"]
    value = spec["value"]
    if op in (">", ">=", "<", "<=", "==num"):
        series = pd.to_numeric(df[column], errors="coerce")
        if op == ">":
            mask = mask & (series > float(value))
        elif op == ">=":
            mask = mask & (series >= float(value))
        elif op == "<":
            mask = mask & (series < float(value))
        elif op == "<=":
            mask = mask & (series <= float(value))
        else:
            mask = mask & (series == float(value))
    elif op == "bool":
        series = df[column]
        if str(series.dtype) == "bool":
            mask = mask & (series == bool(value))
        else:
            truth = {{"true": True, "yes": True, "1": True, "false": False, "no": False, "0": False}}
            mask = mask & (series.astype(str).str.strip().str.lower().map(truth) == bool(value))
    elif op == "nonzero":
        series = pd.to_numeric(df[column], errors="coerce").fillna(0)
        mask = mask & (series != 0)
    else:
        mask = mask & (df[column].astype(str).str.strip().str.lower() == _norm(value))

subset = df.loc[mask].copy()
intent = {candidate.intent!r}
target_column = {candidate.target_column!r}
groupby_column = {candidate.groupby_column!r}
aggregation = {candidate.aggregation!r}
return_property_column = {candidate.return_property_column!r}

if intent == "exists":
    answer = bool(len(subset) > 0)
elif intent == "any_condition":
    answer = bool(len(subset) > 0)
elif intent == "all_condition":
    answer = bool(len(df) > 0 and len(subset) == len(df))
elif intent == "count_filter":
    answer = int(len(subset))
elif intent == "unique_count":
    answer = int(subset[target_column].nunique(dropna=True))
elif intent in ("sum", "mean", "min", "max"):
    values = pd.to_numeric(subset[target_column], errors="coerce").dropna()
    if intent == "sum":
        answer = values.sum()
    elif intent == "mean":
        answer = values.mean()
    elif intent == "min":
        answer = values.min()
    else:
        answer = values.max()
elif intent in ("most_common", "least_common"):
    counts = subset[groupby_column].dropna().astype(str).value_counts()
    answer = counts.idxmax() if intent == "most_common" else counts.idxmin()
elif intent in ("argmax", "argmin"):
    if aggregation == "count":
        grouped = subset.groupby(groupby_column).size()
    else:
        grouped = pd.to_numeric(subset[target_column], errors="coerce").groupby(subset[groupby_column]).agg(aggregation)
    answer = grouped.idxmax() if intent == "argmax" else grouped.idxmin()
elif intent == "winner_property_exists":
    counts = subset.groupby(groupby_column).size().sort_values(ascending=False)
    winner = counts.index[0]
    winning_rows = subset[subset[groupby_column].astype(str) == str(winner)]
    expected = _norm({candidate.grounding.get("property_value")!r})
    answer = bool(winning_rows[return_property_column].astype(str).map(_norm).eq(expected).any())
elif intent == "aggregate_threshold_check":
    values = pd.to_numeric(subset[target_column], errors="coerce").dropna()
    if aggregation == "sum":
        value = values.sum()
    elif aggregation == "mean":
        value = values.mean()
    elif aggregation == "min":
        value = values.min()
    elif aggregation == "max":
        value = values.max()
    else:
        value = len(subset)
    comparator = {candidate.grounding.get("comparator")!r}
    threshold = float({candidate.grounding.get("threshold")!r})
    if comparator == ">":
        answer = bool(value > threshold)
    elif comparator == ">=":
        answer = bool(value >= threshold)
    elif comparator == "<":
        answer = bool(value < threshold)
    elif comparator == "<=":
        answer = bool(value <= threshold)
    else:
        answer = bool(value == threshold)
elif intent == "more_than_comparison":
    counts = subset[groupby_column].dropna().astype(str).value_counts()
    left = {candidate.grounding.get("left_value")!r}
    right = {candidate.grounding.get("right_value")!r}
    answer = bool(counts.get(str(left), 0) > counts.get(str(right), 0))
else:
    answer = None

try:
    if hasattr(answer, "item"):
        answer = answer.item()
except Exception:
    pass
if isinstance(answer, float) and answer.is_integer():
    answer = int(answer)
print("Final answer:", answer)
"""


def _operation_from_question(lower: str) -> str:
    if _is_boolean_question(lower) and any(word in lower for word in ("average", "mean", "total", "sum", "minimum", "maximum", "count")) and re.search(
        r"\b(above|greater than|more than|over|at least|below|less than|under|at most)\s+[-+]?\d",
        lower,
    ):
        return "aggregate_threshold_check"
    if _is_boolean_question(lower) and re.search(r"\bmore\s+.+\s+than\s+.+", lower):
        return "more_than_comparison"
    if re.match(r"^(are all|do all|does all|did all|were all|was every|is every|are every)\b", lower.strip()) or lower.strip().startswith("all "):
        return "all_condition"
    if re.match(r"^(is there any|are there any|do any|does any|did any|were there any|was there any|has any|have any)\b", lower.strip()):
        return "any_condition"
    if _is_boolean_question(lower):
        return "exists"
    if "most common" in lower:
        return "most_common"
    if "least common" in lower or "least number" in lower:
        return "least_common"
    if lower.startswith("which") and any(word in lower for word in ("higher", "highest", "larger", "largest", "most")):
        return "argmax"
    if lower.startswith("which") and any(word in lower for word in ("lower", "lowest", "smaller", "smallest", "least")):
        return "argmin"
    if lower.startswith("how many") or " number of " in f" {lower} " or lower.startswith("count"):
        return "count_filter"
    if any(word in lower for word in ("average", "mean")):
        return "mean"
    if any(word in lower for word in ("total", "sum")):
        return "sum"
    if "youngest" in lower or re.search(r"\b(minimum|min|lowest|smallest)\b", lower):
        return "min"
    if "oldest" in lower or re.search(r"\b(maximum|max|highest|largest)\b", lower):
        return "max"
    return "unknown"


def _detect_filters(question: str, df: pd.DataFrame, numeric_columns: list[str], categorical_columns: list[str]) -> list[QueryFilter]:
    lower = question.lower()
    filters: list[QueryFilter] = []
    threshold = _detect_numeric_threshold(question, numeric_columns)
    if threshold:
        filters.append(threshold)
    zero_filter = _detect_zero_filter(question, numeric_columns)
    if zero_filter:
        filters.append(zero_filter)
    airport_filter = _detect_nonzero_column_phrase(question, numeric_columns)
    if airport_filter:
        filters.append(airport_filter)
    time_filter = _detect_time_phrase(question, df, numeric_columns)
    if time_filter:
        filters.append(time_filter)
    bool_filter = _detect_bool_column_phrase(question, df)
    if bool_filter:
        filters.append(bool_filter)
    for categorical_filter in _detect_categorical_filters(question, df, categorical_columns):
        if not any(item.column == categorical_filter.column and item.value == categorical_filter.value for item in filters):
            filters.append(categorical_filter)
    return filters[:3]


def _detect_numeric_threshold(question: str, numeric_columns: list[str]) -> QueryFilter | None:
    lower = question.lower()
    match = re.search(r"(above|greater than|more than|over|at least|below|less than|under|at most)\s+([-+]?\d+(?:\.\d+)?)", lower)
    if not match:
        return None
    op_text, number = match.groups()
    op = {
        "above": ">",
        "greater than": ">",
        "more than": ">",
        "over": ">",
        "at least": ">=",
        "below": "<",
        "less than": "<",
        "under": "<",
        "at most": "<=",
    }[op_text]
    prefix = lower[: match.start()]
    column, _ = _best_column(prefix or question, numeric_columns, prefer_numeric=True)
    return QueryFilter(column, op, float(number), "numeric_threshold") if column else None


def _detect_aggregate_threshold(question: str, numeric_columns: list[str]) -> tuple[str, str, str, float, float] | None:
    if not numeric_columns:
        return None
    lower = question.lower()
    match = re.search(r"(above|greater than|more than|over|at least|below|less than|under|at most)\s+([-+]?\d+(?:\.\d+)?)", lower)
    if not match:
        return None
    op_text, number = match.groups()
    comparator = {
        "above": ">",
        "greater than": ">",
        "more than": ">",
        "over": ">",
        "at least": ">=",
        "below": "<",
        "less than": "<",
        "under": "<",
        "at most": "<=",
    }[op_text]
    aggregation = "count"
    if any(word in lower for word in ("average", "mean")):
        aggregation = "mean"
    elif any(word in lower for word in ("total", "sum")):
        aggregation = "sum"
    elif any(word in lower for word in ("minimum", "lowest", "smallest")):
        aggregation = "min"
    elif any(word in lower for word in ("maximum", "highest", "largest")):
        aggregation = "max"
    target, score = _best_column(question, numeric_columns, prefer_numeric=True)
    if not target and aggregation != "count":
        return None
    return (target or numeric_columns[0], aggregation, comparator, float(number), score)


def _detect_more_than_comparison(question: str, df: pd.DataFrame, categorical_columns: list[str]) -> tuple[str, str, str, float] | None:
    lower = question.lower()
    if " more " not in f" {lower} " or " than " not in f" {lower} ":
        return None
    candidates: list[tuple[float, str, str, str]] = []
    for column in categorical_columns:
        values = [str(value) for value in df[column].dropna().astype(str).unique().tolist() if 0 < len(str(value)) <= 80]
        hits = []
        for value in values:
            value_norm = _normalize_text(value)
            if len(value_norm) >= 3 and re.search(rf"\b{re.escape(value_norm)}\b", _normalize_text(question)):
                hits.append(value)
        if len(hits) >= 2:
            candidates.append((0.1 + min(0.18, len(hits) * 0.04), column, hits[0], hits[1]))
    candidates.sort(key=lambda item: (-item[0], item[1]))
    if not candidates:
        return None
    score, column, left, right = candidates[0]
    return column, left, right, score


def _detect_zero_filter(question: str, numeric_columns: list[str]) -> QueryFilter | None:
    lower = question.lower()
    if not any(phrase in lower for phrase in ("without any", "no ", "zero")):
        return None
    column, _ = _best_column(question, numeric_columns, prefer_numeric=True)
    return QueryFilter(column, "==num", 0, "zero_phrase") if column else None


def _detect_nonzero_column_phrase(question: str, numeric_columns: list[str]) -> QueryFilter | None:
    lower = question.lower()
    if "airport" not in lower:
        return None
    column, score = _best_column(question, numeric_columns, prefer_numeric=True)
    if column and score > 0:
        return QueryFilter(column, "nonzero", 0, "nonzero_column_phrase")
    return None


def _detect_time_phrase(question: str, df: pd.DataFrame, numeric_columns: list[str]) -> QueryFilter | None:
    lower = question.lower()
    if "midnight" not in lower and "noon" not in lower:
        return None
    hour_columns = [column for column in numeric_columns if any(token in _tokens(column) for token in ("hour", "time"))]
    if not hour_columns:
        return None
    target_value = 0 if "midnight" in lower else 12
    for column in hour_columns:
        values = pd.to_numeric(df[column], errors="coerce").dropna()
        if values.empty:
            continue
        if values.min() <= target_value <= values.max():
            return QueryFilter(column, "==num", target_value, "time_phrase")
    return None


def _detect_bool_column_phrase(question: str, df: pd.DataFrame) -> QueryFilter | None:
    q_tokens = set(_tokens(question))
    lower = question.lower()
    for column in df.columns:
        if str(df[column].dtype) != "bool":
            continue
        c_tokens = set(_tokens(column))
        if c_tokens and c_tokens <= q_tokens:
            value = False if any(phrase in lower for phrase in (f"not {column.lower()}", f"no {column.lower()}")) else True
            return QueryFilter(column, "bool", value, "bool_column_phrase")
    return None


def _detect_categorical_filters(question: str, df: pd.DataFrame, categorical_columns: list[str]) -> list[QueryFilter]:
    lower_norm = _normalize_text(question)
    filters: list[tuple[float, QueryFilter]] = []
    for column in categorical_columns:
        values = [value for value in df[column].dropna().astype(str).unique().tolist() if 0 < len(str(value)) <= 80]
        if len(values) > 300:
            continue
        for value in values:
            value_norm = _normalize_text(value)
            if len(value_norm) < 3:
                continue
            score = 0.0
            if re.search(rf"\b{re.escape(value_norm)}\b", lower_norm):
                score = 0.5 + min(0.3, len(value_norm) / 80)
            elif all(token in lower_norm.split() for token in value_norm.split() if len(token) > 2):
                score = 0.42
            if score > 0:
                filters.append((score, QueryFilter(column, "==str", value, "categorical_value_scan")))
    filters.sort(key=lambda item: (-item[0], item[1].column, str(item[1].value)))
    return [item[1] for item in filters[:2]]


def _compile_boolean_winner_property(question: str, file_path: Path, df: pd.DataFrame, categorical_columns: list[str]) -> QueryCandidate | None:
    lower = question.lower()
    if not _is_boolean_question(lower) or " most " not in f" {lower} ":
        return None
    groupby, group_score = _best_column(question, categorical_columns)
    property_filter = _detect_categorical_filters(question, df, [column for column in categorical_columns if column != groupby])
    if not groupby or not property_filter:
        return None
    prop = property_filter[0]
    return _candidate(
        file_path,
        "winner_property_exists",
        groupby_column=groupby,
        return_property_column=prop.column,
        filters=[],
        confidence=0.66 + group_score,
        grounding={"groupby_score": group_score, "property_column": prop.column, "property_value": prop.value},
    )


def _best_column(question: str, columns: list[str], prefer_numeric: bool = False) -> tuple[str | None, float]:
    if not columns:
        return None, 0.0
    q_tokens = set(_tokens(question))
    scored: list[tuple[float, str]] = []
    for column in columns:
        c_tokens = set(_tokens(column))
        if not c_tokens:
            continue
        overlap = len(q_tokens & c_tokens)
        phrase_bonus = 1 if _normalize_text(column) in _normalize_text(question) else 0
        synonym_bonus = _synonym_bonus(q_tokens, c_tokens)
        score = (overlap + phrase_bonus + synonym_bonus) / max(3, len(c_tokens))
        if _looks_like_identifier_column(column) and len(columns) > 1:
            score -= 0.18
        if prefer_numeric and any(token in c_tokens for token in ("amount", "count", "number", "score", "age", "salary", "spend", "revenue", "tip", "fare", "fee")):
            score += 0.05
        scored.append((score, column))
    scored.sort(key=lambda item: (-item[0], item[1]))
    if scored and scored[0][0] > 0:
        return scored[0][1], min(0.28, scored[0][0] * 0.2)
    if len(columns) == 1:
        return columns[0], 0.08
    return None, 0.0


def _best_groupby_column(question: str, columns: list[str], target_column: str | None) -> tuple[str | None, float]:
    non_id = [column for column in columns if column != target_column and not _looks_like_identifier_column(column)]
    candidates = non_id or [column for column in columns if column != target_column]
    return _best_column(question, candidates)


def _looks_like_identifier_column(column: str) -> bool:
    lower = column.lower()
    return lower == "id" or lower.endswith("_id") or lower.endswith(" id") or lower in {"customerid", "orderid"}


def _is_numeric_series(series: pd.Series) -> bool:
    converted = pd.to_numeric(series, errors="coerce")
    non_missing = series.notna().sum()
    return bool(non_missing and converted.notna().sum() >= max(1, int(non_missing * 0.9)))


def _is_boolean_question(lower: str) -> bool:
    return bool(re.match(r"^(is|does|do|are|was|were|can|has|have|did)\b", lower.strip()))


def _compiler_group_has_clear_margin(groups: list[list[QueryExecutionResult]], margin: float) -> bool:
    best_group = groups[0]
    second_group = groups[1]
    best_confidence = max(item.confidence for item in best_group)
    second_confidence = max(item.confidence for item in second_group)
    best_intents = {item.intent for item in best_group}
    second_intents = {item.intent for item in second_group}
    if len(best_group) >= 2 and len(second_group) <= 1:
        return True
    if best_confidence - second_confidence >= margin:
        return True
    if len(best_intents) >= 2 and not (best_intents & second_intents):
        return True
    return False


def _answer_type_valid(answer: str | None, expected_answer_type: str, *, boolean_forced: bool = False) -> bool:
    if answer is None or str(answer).strip() == "":
        return False
    text = str(answer).strip().lower()
    if expected_answer_type == "boolean":
        allowed = {"true", "false"} if boolean_forced else {"true", "false", "yes", "no"}
        return text in allowed
    if expected_answer_type == "number":
        cleaned = text.replace(",", "").removeprefix("$").removesuffix("%")
        return bool(re.fullmatch(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)", cleaned))
    return True


def _tokens(text: str) -> list[str]:
    return [token for token in re.split(r"[^a-z0-9]+", text.lower()) if token and token not in _STOPWORDS]


def _normalize_text(text: Any) -> str:
    return " ".join(_tokens(str(text)))


def _synonym_bonus(q_tokens: set[str], c_tokens: set[str]) -> int:
    groups = [
        {"salary", "wage", "income", "gross"},
        {"tip", "tips", "gratuity"},
        {"borough", "city", "region", "country", "area"},
        {"sibling", "siblings", "spouse", "spouses", "sibsp"},
        {"study", "studies", "education", "level"},
        {"body", "complexity", "shape"},
        {"complaint", "complaints"},
    ]
    return sum(1 for group in groups if q_tokens & group and c_tokens & group)


_STOPWORDS = {
    "a",
    "an",
    "and",
    "any",
    "are",
    "as",
    "at",
    "been",
    "by",
    "did",
    "do",
    "does",
    "for",
    "from",
    "has",
    "have",
    "how",
    "in",
    "is",
    "made",
    "many",
    "of",
    "on",
    "or",
    "the",
    "there",
    "to",
    "was",
    "were",
    "what",
    "which",
    "with",
}
