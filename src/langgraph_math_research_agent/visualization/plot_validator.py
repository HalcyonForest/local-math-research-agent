from __future__ import annotations

from pathlib import Path


def validate_plot_spec(spec: dict, known_artifact_ids: set[str] | None = None) -> dict:
    errors = []
    if not spec.get("title"):
        errors.append("missing title")
    if spec.get("plot_type") in {"line", "scatter", "bar"}:
        if not spec.get("x_label"):
            errors.append("missing x_label")
        if not spec.get("y_label"):
            errors.append("missing y_label")
    if not spec.get("source_artifact_ids"):
        errors.append("missing source artifacts")
    if known_artifact_ids is not None:
        missing = [a for a in spec.get("source_artifact_ids", []) if a not in known_artifact_ids]
        if missing:
            errors.append(f"unknown source artifacts: {missing}")
    return {"status": "passed" if not errors else "failed", "errors": errors}


def validate_plot_file(result: dict) -> dict:
    errors = []
    for key in ["plot_file", "data_file"]:
        if not result.get(key) or not Path(result[key]).exists():
            errors.append(f"missing {key}")
    return {"status": "passed" if not errors else "failed", "errors": errors}
