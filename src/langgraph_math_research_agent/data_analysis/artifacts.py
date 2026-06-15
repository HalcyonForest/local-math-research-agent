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


def build_artifact_context(artifacts: list[dict[str, Any]], *, max_chars: int = 3500) -> str:
    if not artifacts:
        return ""
    sections = ["DATA ARTIFACTS"]
    for artifact in artifacts:
        if artifact.get("artifact_type") == "DatasetSchemaArtifact":
            sections.append(
                f"- {artifact['file_name']}: {artifact['row_count']} rows, columns={artifact['columns']}, "
                f"sample={artifact.get('sample_rows', [])[:3]}"
            )
        elif artifact.get("artifact_type") == "ColumnStatsArtifact":
            sections.append(f"- stats for {artifact['file_name']}: {artifact.get('stats', {})}")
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

