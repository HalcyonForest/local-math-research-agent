from __future__ import annotations

import re
import string
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class ResolvedColumn:
    file_name: str
    column: str
    query: str
    method: str
    confidence: float
    dtype: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ResolvedValue:
    file_name: str
    column: str
    value: str
    query: str
    method: str
    confidence: float
    matched_row_count: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CandidateFilter:
    file_name: str
    column: str
    value: str
    match_method: str
    matched_row_count: int
    sample_rows: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GroundingProbeReport:
    artifact_id: str
    artifact_type: str
    resolved_columns: list[ResolvedColumn]
    resolved_values: list[ResolvedValue]
    candidate_filters: list[CandidateFilter]
    likely_operations: list[str]
    required_operations: list[str]
    warnings: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "artifact_type": self.artifact_type,
            "resolved_columns": [item.to_dict() for item in self.resolved_columns],
            "resolved_values": [item.to_dict() for item in self.resolved_values],
            "candidate_filters": [item.to_dict() for item in self.candidate_filters],
            "likely_operations": self.likely_operations,
            "required_operations": self.required_operations,
            "warnings": self.warnings,
        }


def build_grounding_probe(
    question: str,
    data_files: list[Path],
    artifacts: list[dict[str, Any]],
) -> GroundingProbeReport:
    del artifacts  # The probe reads only task question and CSV contents.
    frames: list[tuple[Path, pd.DataFrame]] = []
    for path in data_files:
        try:
            frames.append((path, pd.read_csv(path)))
        except Exception:
            continue

    resolved_columns = _resolve_columns(question, frames)
    resolved_values = _resolve_values(question, frames)
    candidate_filters = _candidate_filters(frames, resolved_values)
    likely_operations = _likely_operations(question)
    required_operations = _required_operations(likely_operations)
    warnings = _warnings(resolved_columns, resolved_values, candidate_filters, likely_operations)
    return GroundingProbeReport(
        artifact_id="grounding_probe:deterministic",
        artifact_type="GroundingProbeArtifact",
        resolved_columns=resolved_columns,
        resolved_values=resolved_values,
        candidate_filters=candidate_filters,
        likely_operations=likely_operations,
        required_operations=required_operations,
        warnings=warnings,
    )


def build_grounding_probe_context(report: GroundingProbeReport | dict[str, Any], max_chars: int = 1200) -> str:
    data = report.to_dict() if isinstance(report, GroundingProbeReport) else report
    if not data:
        return ""
    lines = ["GROUNDING PROBE", "Use this target-free probe to ground schema, values, filters, and operations."]
    columns = data.get("resolved_columns", [])[:8]
    if columns:
        lines.append("Resolved columns:")
        for item in columns:
            lines.append(
                f"- {item.get('column')} in {item.get('file_name')} via {item.get('method')} "
                f"conf={float(item.get('confidence') or 0):.2f}"
            )
    values = data.get("resolved_values", [])[:8]
    if values:
        lines.append("Resolved values:")
        for item in values:
            lines.append(
                f"- {item.get('value')} in {item.get('column')} rows={item.get('matched_row_count')} "
                f"via {item.get('method')}"
            )
    filters = data.get("candidate_filters", [])[:6]
    if filters:
        lines.append("Candidate filters:")
        for item in filters:
            lines.append(f"- {item.get('column')} == {item.get('value')} -> rows={item.get('matched_row_count')}")
    if data.get("likely_operations"):
        lines.append(f"Likely operations: {data.get('likely_operations')}")
    if data.get("required_operations"):
        lines.append(f"Required pandas operations: {data.get('required_operations')}")
    warning_tags = [warning.get("type") for warning in data.get("warnings", [])[:8]]
    if warning_tags:
        lines.append(f"Warnings: {warning_tags}")
    text = "\n".join(lines)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 48].rstrip() + "\n... [grounding probe truncated]"


def _resolve_columns(question: str, frames: list[tuple[Path, pd.DataFrame]]) -> list[ResolvedColumn]:
    question_norm = _norm(question)
    tokens = set(_tokens(question))
    matches: list[ResolvedColumn] = []
    for path, df in frames:
        for column in df.columns:
            column_text = str(column)
            alias = _column_alias(column_text)
            alias_norm = _norm(alias)
            column_norm = _norm(column_text)
            column_tokens = set(_tokens(alias))
            if column_norm and column_norm in question_norm:
                method, confidence, query = "exact_column", 1.0, column_text
            elif alias_norm and alias_norm in question_norm:
                method, confidence, query = "alias_column", 0.92, alias
            elif column_tokens and tokens.intersection(column_tokens):
                overlap = len(tokens.intersection(column_tokens)) / max(1, len(column_tokens))
                method, confidence, query = "token_overlap", min(0.85, 0.45 + overlap), alias
            else:
                continue
            matches.append(
                ResolvedColumn(
                    file_name=path.name,
                    column=column_text,
                    query=query,
                    method=method,
                    confidence=confidence,
                    dtype=str(df[column].dtype),
                )
            )
    matches.sort(key=lambda item: (-item.confidence, item.file_name, item.column))
    return matches[:12]


def _resolve_values(question: str, frames: list[tuple[Path, pd.DataFrame]]) -> list[ResolvedValue]:
    question_norm = _norm(question)
    question_punct = _norm_punct(question)
    hits: list[ResolvedValue] = []
    for path, df in frames:
        for column in df.columns:
            if pd.api.types.is_numeric_dtype(df[column]) and df[column].nunique(dropna=True) > 30:
                continue
            values = [str(value) for value in df[column].dropna().astype(str).unique().tolist() if 0 < len(str(value)) <= 80]
            if len(values) > 500:
                continue
            for value in values:
                value_norm = _norm(value)
                value_punct = _norm_punct(value)
                if len(value_norm) < 2:
                    continue
                if re.search(rf"\b{re.escape(value_norm)}\b", question_norm):
                    method, confidence = "exact_value", 0.95
                elif value_norm in question_norm:
                    method, confidence = "case_insensitive_value", 0.88
                elif value_punct and value_punct in question_punct:
                    method, confidence = "punctuation_normalized_value", 0.8
                else:
                    continue
                row_count = int((df[column].astype(str).str.strip().str.lower() == value.lower().strip()).sum())
                hits.append(
                    ResolvedValue(
                        file_name=path.name,
                        column=str(column),
                        value=value,
                        query=value,
                        method=method,
                        confidence=confidence,
                        matched_row_count=row_count,
                    )
                )
    hits.sort(key=lambda item: (-item.confidence, -item.matched_row_count, item.file_name, item.column, item.value))
    return hits[:12]


def _candidate_filters(frames: list[tuple[Path, pd.DataFrame]], values: list[ResolvedValue]) -> list[CandidateFilter]:
    filters: list[CandidateFilter] = []
    frame_by_name = {path.name: df for path, df in frames}
    for value in values:
        df = frame_by_name.get(value.file_name)
        if df is None or value.column not in df.columns:
            continue
        mask = df[value.column].astype(str).str.strip().str.lower() == value.value.lower().strip()
        matched = df[mask]
        filters.append(
            CandidateFilter(
                file_name=value.file_name,
                column=value.column,
                value=value.value,
                match_method=value.method,
                matched_row_count=int(mask.sum()),
                sample_rows=matched.head(2).to_dict(orient="records"),
            )
        )
    return filters[:12]


def _likely_operations(question: str) -> list[str]:
    lower = question.lower()
    operations: list[str] = []
    if any(phrase in lower for phrase in ("unique", "distinct", "different")):
        operations.append("unique_count")
    if any(phrase in lower for phrase in ("missing", "null", "nan", "not specified", "unspecified", "valid", "invalid")):
        operations.append("missingness")
    if any(phrase in lower for phrase in ("mean", "average", "avg")):
        operations.append("mean")
    if any(phrase in lower for phrase in ("most common", "least common", "most frequent", "least frequent", "highest", "lowest", "largest", "smallest", "best", "worst")):
        operations.append("groupby_rank")
    if _is_boolean_question(lower):
        operations.append("boolean_exists")
    if re.search(r"\b(greater than|less than|more than|fewer than|at least|at most|under|over|above|below)\b|[<>]=?", lower):
        operations.append("threshold_check")
    if not operations:
        operations.append("scalar_lookup")
    return operations


def _required_operations(operations: list[str]) -> list[str]:
    mapping = {
        "unique_count": ["nunique", "drop_duplicates"],
        "missingness": ["isna", "isnull", "notna", "notnull"],
        "mean": ["mean"],
        "groupby_rank": ["value_counts", "groupby", "sort_values", "idxmax", "idxmin"],
        "boolean_exists": ["any", "all", "len", "shape"],
        "threshold_check": [">", "<", ">=", "<=", "any", "sum", "len"],
        "scalar_lookup": [],
    }
    required: list[str] = []
    for operation in operations:
        for item in mapping.get(operation, []):
            if item not in required:
                required.append(item)
    return required


def _warnings(
    columns: list[ResolvedColumn],
    values: list[ResolvedValue],
    filters: list[CandidateFilter],
    operations: list[str],
) -> list[dict[str, Any]]:
    warnings: list[dict[str, Any]] = []
    by_alias: dict[str, list[ResolvedColumn]] = {}
    for column in columns:
        by_alias.setdefault(_norm(_column_alias(column.column)), []).append(column)
    for alias, items in by_alias.items():
        if alias and len(items) > 1:
            warnings.append({"type": "ambiguous_column_match", "columns": [item.column for item in items]})
    for value in values:
        if value.method in {"case_insensitive_value", "punctuation_normalized_value"}:
            warnings.append({"type": "case_or_punctuation_value_match", "column": value.column, "value": value.value})
    for candidate in filters:
        if candidate.matched_row_count == 0:
            warnings.append({"type": "zero_row_filter", "column": candidate.column, "value": candidate.value})
    if operations == ["scalar_lookup"] and not columns and not values:
        warnings.append({"type": "unsupported_operation", "reason": "no clear column, value, or operation grounding"})
    return warnings


def _is_boolean_question(lower: str) -> bool:
    return bool(re.match(r"\s*(is|are|was|were|does|do|did|can|has|have|had)\b", lower)) or " there any " in f" {lower} "


def _column_alias(column: str) -> str:
    return re.sub(r"<gx:[^>]+>", "", column).strip()


def _tokens(text: str) -> list[str]:
    return [token for token in re.split(r"[^a-z0-9]+", text.lower()) if len(token) > 2]


def _norm(text: Any) -> str:
    return " ".join(_tokens(str(text)))


def _norm_punct(text: Any) -> str:
    cleaned = str(text).lower().translate(str.maketrans("", "", string.punctuation))
    return " ".join(token for token in cleaned.split() if token)
