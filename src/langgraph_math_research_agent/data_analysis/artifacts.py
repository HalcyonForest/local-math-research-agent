from __future__ import annotations

import csv
import statistics
from pathlib import Path
from typing import Any


def build_dataset_artifacts(data_files: list[Path], *, max_rows: int = 5) -> list[dict[str, Any]]:
    artifacts: list[dict[str, Any]] = []
    for path in data_files:
        rows = _read_rows(path)
        columns = list(rows[0].keys()) if rows else []
        artifacts.append(
            {
                "artifact_id": f"schema:{path.name}",
                "artifact_type": "DatasetSchemaArtifact",
                "file": str(path),
                "file_name": path.name,
                "row_count": len(rows),
                "columns": columns,
                "dtypes": {column: _infer_type([row.get(column, "") for row in rows]) for column in columns},
                "missing_by_column": {column: sum(1 for row in rows if row.get(column, "") in {"", None}) for column in columns},
                "likely_keys": _likely_keys(rows, columns),
                "date_columns": _date_columns(rows, columns),
                "sample_rows": rows[:max_rows],
            }
        )
        artifacts.append(
            {
                "artifact_id": f"stats:{path.name}",
                "artifact_type": "ColumnStatsArtifact",
                "file": str(path),
                "file_name": path.name,
                "stats": _column_stats(rows, columns),
            }
        )
    return artifacts


def build_analysis_plan(question: str, artifacts: list[dict[str, Any]]) -> dict[str, Any]:
    """Build a compact target-free analysis plan from the question and schema."""
    lower = question.lower()
    schema_artifacts = [artifact for artifact in artifacts if artifact.get("artifact_type") == "DatasetSchemaArtifact"]
    available_columns = {
        artifact.get("file_name"): artifact.get("columns", [])
        for artifact in schema_artifacts
    }
    relevant_columns = _relevant_columns(lower, schema_artifacts)
    operations = _planned_operations(lower)
    sanity_checks = _planned_sanity_checks(lower, operations)
    return {
        "artifact_id": "analysis_plan:deterministic",
        "artifact_type": "AnalysisPlanArtifact",
        "question": question,
        "available_columns": available_columns,
        "relevant_columns": relevant_columns,
        "planned_operations": operations,
        "sanity_checks": sanity_checks,
        "warning": "This plan is target-free and should be verified with executed code.",
    }


def build_code_artifact(code: str | None, *, status: str) -> dict[str, Any]:
    return {
        "artifact_id": "analysis_code:primary",
        "artifact_type": "AnalysisCodeArtifact",
        "status": status,
        "code": code or "",
    }


def build_result_artifact(execution: dict[str, Any]) -> dict[str, Any]:
    return {
        "artifact_id": "analysis_result:primary",
        "artifact_type": "AnalysisResultArtifact",
        "status": execution.get("status", "not_run"),
        "answer": execution.get("answer"),
        "stdout": execution.get("stdout", ""),
        "stderr": execution.get("stderr", ""),
        "returncode": execution.get("returncode"),
    }


def build_verification_artifact(verification: dict[str, Any], *, primary_answer: str | None, answer_match: bool) -> dict[str, Any]:
    return {
        "artifact_id": "verification:independent_query",
        "artifact_type": "VerificationArtifact",
        "status": verification.get("status", "not_run"),
        "primary_answer": primary_answer,
        "verification_answer": verification.get("answer"),
        "answer_match": answer_match,
        "stdout": verification.get("stdout", ""),
        "stderr": verification.get("stderr", ""),
        "returncode": verification.get("returncode"),
    }


def build_compiler_artifacts(
    *,
    candidates: list[dict[str, Any]],
    results: list[dict[str, Any]],
    selection: dict[str, Any],
) -> list[dict[str, Any]]:
    return [
        {
            "artifact_id": "compiler:candidates",
            "artifact_type": "CompilerCandidatesArtifact",
            "candidate_count": len(candidates),
            "intents": [candidate.get("intent") for candidate in candidates],
            "candidates": candidates,
            "warning": "Compiler candidates are target-free deterministic hypotheses, not oracle evidence.",
        },
        {
            "artifact_id": "compiler:executions",
            "artifact_type": "CompilerExecutionArtifact",
            "execution_success_count": sum(1 for result in results if result.get("status") == "passed"),
            "results": results,
        },
        {
            "artifact_id": "compiler:selection",
            "artifact_type": "CompilerSelectionArtifact",
            **selection,
        },
    ]


def build_hypothesis_record(
    *,
    answer: str | None,
    source: str,
    evidence_artifact_ids: list[str],
    verifier_status: str,
    contradiction_count: int = 0,
) -> dict[str, Any]:
    return {
        "candidate_id": "data_candidate_1",
        "candidate_answer": answer,
        "source": source,
        "evidence_artifact_ids": evidence_artifact_ids,
        "verifier_status": verifier_status,
        "contradiction_count": contradiction_count,
    }


def build_hypothesis_ledger_artifact(hypotheses: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "artifact_id": "hypothesis_ledger:data",
        "artifact_type": "HypothesisLedgerArtifact",
        "hypotheses": hypotheses,
        "supported_count": sum(1 for item in hypotheses if item.get("verifier_status") in {"supported", "verified"}),
        "refuted_count": sum(1 for item in hypotheses if item.get("verifier_status") == "refuted"),
    }


def build_evidence_selection_artifact(
    *,
    selected_answer: str | None,
    selected_evidence_ids: list[str],
    rejected_evidence_ids: list[str],
    basis: str,
    evidence_tier: str,
) -> dict[str, Any]:
    return {
        "artifact_id": "evidence_selection:data",
        "artifact_type": "EvidenceSelectionArtifact",
        "selected_answer": selected_answer,
        "selected_evidence_ids": selected_evidence_ids,
        "rejected_evidence_ids": rejected_evidence_ids,
        "selection_basis": basis,
        "evidence_tier": evidence_tier,
    }


def build_artifact_context(artifacts: list[dict[str, Any]], *, max_chars: int = 3500) -> str:
    if not artifacts:
        return ""
    sections = ["DATA ARTIFACTS"]
    for artifact in artifacts:
        if artifact.get("artifact_type") == "DatasetSchemaArtifact":
            sections.append(
                f"- {artifact['file_name']}: {artifact['row_count']} rows, columns={artifact['columns']}, "
                f"dtypes={artifact.get('dtypes', {})}, missing={artifact.get('missing_by_column', {})}, "
                f"likely_keys={artifact.get('likely_keys', [])}, "
                f"sample={artifact.get('sample_rows', [])[:3]}"
            )
        elif artifact.get("artifact_type") == "ColumnStatsArtifact":
            sections.append(f"- stats for {artifact['file_name']}: {artifact.get('stats', {})}")
        elif artifact.get("artifact_type") == "AnalysisPlanArtifact":
            sections.append(
                f"- analysis plan: operations={artifact.get('planned_operations', [])}, "
                f"relevant_columns={artifact.get('relevant_columns', {})}, "
                f"sanity_checks={artifact.get('sanity_checks', [])}"
            )
        elif artifact.get("artifact_type") == "VerificationArtifact":
            sections.append(
                f"- verification: status={artifact.get('status')}, answer_match={artifact.get('answer_match')}, "
                f"verification_answer={artifact.get('verification_answer')}"
            )
        elif artifact.get("artifact_type") == "ExpertKnowledgeCardsArtifact":
            sections.append(
                f"- expert cards: control={artifact.get('control')}, card_ids={artifact.get('card_ids', [])}, "
                f"warning={artifact.get('warning')}"
            )
        elif artifact.get("artifact_type") == "PlaybookSelectionArtifact":
            sections.append(
                f"- playbooks: control={artifact.get('control')}, task_types={artifact.get('task_types', [])}, "
                f"playbook_ids={artifact.get('selected_playbook_ids', [])}, warning={artifact.get('warning')}"
            )
        elif artifact.get("artifact_type") == "CompilerSelectionArtifact":
            sections.append(
                f"- compiler selection: selected={artifact.get('selected')}, basis={artifact.get('basis')}, "
                f"answer={artifact.get('answer')}, confidence={artifact.get('confidence')}"
            )
    text = "\n".join(sections)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 80].rstrip() + "\n... [artifact context truncated]"


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return [dict(row) for row in csv.DictReader(f)]


def _column_stats(rows: list[dict[str, str]], columns: list[str]) -> dict[str, Any]:
    stats: dict[str, Any] = {}
    for column in columns:
        values = [row.get(column, "") for row in rows]
        missing = sum(1 for value in values if value in {"", None})
        numeric = [_to_float(value) for value in values]
        numeric_values = [value for value in numeric if value is not None]
        if numeric_values and len(numeric_values) >= max(1, len(values) - missing):
            stats[column] = {
                "type": "numeric",
                "missing": missing,
                "min": min(numeric_values),
                "max": max(numeric_values),
                "mean": round(statistics.fmean(numeric_values), 6),
            }
        else:
            distinct = sorted({str(value) for value in values if value not in {"", None}})
            stats[column] = {
                "type": "categorical",
                "missing": missing,
                "unique_count": len(distinct),
                "examples": distinct[:8],
            }
    return stats


def _to_float(value: Any) -> float | None:
    try:
        if value in {"", None}:
            return None
        return float(value)
    except Exception:
        return None


def _infer_type(values: list[Any]) -> str:
    non_missing = [value for value in values if value not in {"", None}]
    if not non_missing:
        return "empty"
    numeric = [_to_float(value) for value in non_missing]
    if all(value is not None for value in numeric):
        return "numeric"
    if _looks_like_date_column(non_missing):
        return "datetime_like"
    return "categorical"


def _looks_like_date_column(values: list[Any]) -> bool:
    sample = [str(value).strip() for value in values[:20]]
    if not sample:
        return False
    hits = 0
    for value in sample:
        if len(value) >= 8 and any(sep in value for sep in ("-", "/", ".")) and any(ch.isdigit() for ch in value):
            hits += 1
    return hits >= max(1, len(sample) // 2)


def _likely_keys(rows: list[dict[str, str]], columns: list[str]) -> list[str]:
    keys: list[str] = []
    for column in columns:
        values = [row.get(column, "") for row in rows]
        non_missing = [value for value in values if value not in {"", None}]
        unique_count = len(set(non_missing))
        lower = column.lower()
        if non_missing and unique_count == len(non_missing) and (lower.endswith("_id") or lower == "id" or "id" in lower):
            keys.append(column)
    return keys


def _date_columns(rows: list[dict[str, str]], columns: list[str]) -> list[str]:
    return [column for column in columns if _infer_type([row.get(column, "") for row in rows]) == "datetime_like"]


def _relevant_columns(question_lower: str, schema_artifacts: list[dict[str, Any]]) -> dict[str, list[str]]:
    relevant: dict[str, list[str]] = {}
    tokens = {token for token in question_lower.replace("_", " ").split() if len(token) > 2}
    for artifact in schema_artifacts:
        columns = artifact.get("columns", [])
        matched = []
        for column in columns:
            column_lower = str(column).lower()
            column_parts = set(column_lower.replace("_", " ").split())
            if column_lower in question_lower or tokens.intersection(column_parts):
                matched.append(column)
        relevant[artifact.get("file_name", "unknown")] = matched or columns[: min(4, len(columns))]
    return relevant


def _planned_operations(question_lower: str) -> list[str]:
    operations: list[str] = []
    if any(word in question_lower for word in ("total", "sum", "revenue")):
        operations.append("aggregate_sum")
    if any(word in question_lower for word in ("average", "mean")):
        operations.append("aggregate_mean")
    if any(word in question_lower for word in ("higher", "larger", "largest", "most", "top", "best", "maximum")):
        operations.append("rank_descending")
    if any(word in question_lower for word in ("lower", "smaller", "least", "minimum", "fewest", "worst")):
        operations.append("rank_ascending")
    if any(word in question_lower for word in ("by", "per", "segment", "region", "category", "group")):
        operations.append("groupby")
    if any(word in question_lower for word in ("count", "number of", "how many")):
        operations.append("count_rows")
    return operations or ["inspect_schema", "compute_requested_value"]


def _planned_sanity_checks(question_lower: str, operations: list[str]) -> list[str]:
    checks = ["confirm referenced columns exist", "check missing values before aggregation"]
    if any(op.startswith("aggregate") for op in operations):
        checks.append("compare aggregate against row-level values")
    if "groupby" in operations or any(op.startswith("rank") for op in operations):
        checks.append("verify group sizes before ranking")
    if "count_rows" in operations:
        checks.append("compare count against filtered row count")
    if "percent" in question_lower or "%" in question_lower:
        checks.append("validate denominator and percent scale")
    return checks
