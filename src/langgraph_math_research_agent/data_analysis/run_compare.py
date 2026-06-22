from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from langgraph_math_research_agent.data_analysis.scoring import score_data_prediction


def load_predictions(path: str | Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with Path(path).expanduser().open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def compare_prediction_runs(
    baseline_predictions: list[dict[str, Any]],
    variant_predictions: list[dict[str, Any]],
    *,
    baseline_name: str = "baseline",
    variant_name: str = "variant",
) -> dict[str, Any]:
    baseline_by_id = {str(row.get("problem_id")): row for row in baseline_predictions}
    variant_by_id = {str(row.get("problem_id")): row for row in variant_predictions}
    problem_ids = sorted(set(baseline_by_id) | set(variant_by_id))
    rows = [
        _compare_problem(
            problem_id=problem_id,
            baseline=baseline_by_id.get(problem_id),
            variant=variant_by_id.get(problem_id),
        )
        for problem_id in problem_ids
    ]
    return {
        "baseline_name": baseline_name,
        "variant_name": variant_name,
        "summary": summarize_comparison(rows, baseline_name=baseline_name, variant_name=variant_name),
        "rows": rows,
    }


def summarize_comparison(rows: list[dict[str, Any]], *, baseline_name: str = "baseline", variant_name: str = "variant") -> dict[str, Any]:
    matched = [row for row in rows if row["status"] != "missing_pair"]
    n = len(matched)
    baseline_correct = sum(1 for row in matched if row["baseline_correct"])
    variant_correct = sum(1 for row in matched if row["variant_correct"])
    fixed = [row for row in matched if row["status"] == "fixed"]
    regressed = [row for row in matched if row["status"] == "regressed"]
    return {
        "baseline_name": baseline_name,
        "variant_name": variant_name,
        "matched_count": n,
        "missing_pair_count": sum(1 for row in rows if row["status"] == "missing_pair"),
        "baseline_accuracy": baseline_correct / max(1, n),
        "variant_accuracy": variant_correct / max(1, n),
        "accuracy_delta": (variant_correct - baseline_correct) / max(1, n),
        "fixed_count": len(fixed),
        "regression_count": len(regressed),
        "net_gain_count": len(fixed) - len(regressed),
        "unchanged_correct_count": sum(1 for row in matched if row["status"] == "unchanged_correct"),
        "unchanged_wrong_count": sum(1 for row in matched if row["status"] == "unchanged_wrong"),
        "baseline_basis_counts": _counts(row.get("baseline_basis") for row in matched),
        "variant_basis_counts": _counts(row.get("variant_basis") for row in matched),
        "fixed_variant_basis_counts": _counts(row.get("variant_basis") for row in fixed),
        "regressed_variant_basis_counts": _counts(row.get("variant_basis") for row in regressed),
        "variant_semantic_risk_counts": _counts(flag for row in matched for flag in row.get("variant_semantic_risk_flags", [])),
        "variant_playbook_frequency": _counts(playbook for row in matched for playbook in row.get("variant_playbook_ids", [])),
        "variant_task_type_counts": _counts(task_type for row in matched for task_type in row.get("variant_task_types", [])),
        "avg_baseline_latency_sec": _avg(row.get("baseline_latency_sec") for row in matched),
        "avg_variant_latency_sec": _avg(row.get("variant_latency_sec") for row in matched),
        "avg_latency_delta_sec": _avg(row.get("variant_latency_sec") for row in matched) - _avg(row.get("baseline_latency_sec") for row in matched),
        "baseline_repair_attempt_rate": sum(1 for row in matched if row.get("baseline_repair_attempted")) / max(1, n),
        "variant_repair_attempt_rate": sum(1 for row in matched if row.get("variant_repair_attempted")) / max(1, n),
        "baseline_code_success_rate": sum(1 for row in matched if row.get("baseline_code_execution_passed")) / max(1, n),
        "variant_code_success_rate": sum(1 for row in matched if row.get("variant_code_execution_passed")) / max(1, n),
        "baseline_independent_verified_rate": sum(1 for row in matched if row.get("baseline_independent_verification_passed")) / max(1, n),
        "variant_independent_verified_rate": sum(1 for row in matched if row.get("variant_independent_verification_passed")) / max(1, n),
        "verdict": _verdict(len(fixed), len(regressed), variant_correct - baseline_correct),
    }


def write_comparison_report(report: dict[str, Any], output_dir: str | Path) -> None:
    out = Path(output_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    (out / "comparison.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_csv(report, out / "comparison.csv")
    (out / "comparison.md").write_text(_markdown_report(report), encoding="utf-8")


def _compare_problem(*, problem_id: str, baseline: dict[str, Any] | None, variant: dict[str, Any] | None) -> dict[str, Any]:
    if baseline is None or variant is None:
        return {
            "problem_id": problem_id,
            "status": "missing_pair",
            "baseline_present": baseline is not None,
            "variant_present": variant is not None,
            "baseline_correct": False,
            "variant_correct": False,
        }
    target = variant.get("target_answer", baseline.get("target_answer"))
    baseline_correct = bool(score_data_prediction(baseline.get("final_answer"), target).get("is_correct"))
    variant_correct = bool(score_data_prediction(variant.get("final_answer"), target).get("is_correct"))
    status = _status(baseline_correct, variant_correct)
    return {
        "problem_id": problem_id,
        "question": variant.get("question") or baseline.get("question"),
        "status": status,
        "baseline_correct": baseline_correct,
        "variant_correct": variant_correct,
        "baseline_answer": baseline.get("final_answer"),
        "variant_answer": variant.get("final_answer"),
        "target_answer": target,
        "baseline_basis": baseline.get("evidence_selection_basis"),
        "variant_basis": variant.get("evidence_selection_basis"),
        "baseline_tier": baseline.get("evidence_tier"),
        "variant_tier": variant.get("evidence_tier"),
        "baseline_code_execution_passed": bool(baseline.get("code_execution_passed")),
        "variant_code_execution_passed": bool(variant.get("code_execution_passed")),
        "baseline_independent_verification_passed": bool(baseline.get("independent_verification_passed")),
        "variant_independent_verification_passed": bool(variant.get("independent_verification_passed")),
        "baseline_repair_attempted": bool(baseline.get("repair_attempted")),
        "variant_repair_attempted": bool(variant.get("repair_attempted")),
        "baseline_latency_sec": float(baseline.get("latency_sec") or 0.0),
        "variant_latency_sec": float(variant.get("latency_sec") or 0.0),
        "variant_semantic_risk_flags": variant.get("semantic_risk_flags") or [],
        "variant_playbook_ids": variant.get("selected_playbook_ids") or [],
        "variant_task_types": (variant.get("task_type_report") or {}).get("task_types", []),
        "variant_playbook_obligation_passed": variant.get("playbook_obligation_passed"),
        "variant_playbook_repair_triggered": bool(variant.get("playbook_repair_triggered")),
        "variant_portfolio_overrode": bool(variant.get("portfolio_overrode")),
        "variant_failed_only_repair_selected": bool(variant.get("failed_only_repair_selected")),
    }


def _status(baseline_correct: bool, variant_correct: bool) -> str:
    if not baseline_correct and variant_correct:
        return "fixed"
    if baseline_correct and not variant_correct:
        return "regressed"
    if baseline_correct and variant_correct:
        return "unchanged_correct"
    return "unchanged_wrong"


def _write_csv(report: dict[str, Any], path: Path) -> None:
    rows = report.get("rows", [])
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys = [
        "problem_id",
        "status",
        "question",
        "baseline_answer",
        "variant_answer",
        "target_answer",
        "baseline_basis",
        "variant_basis",
        "baseline_tier",
        "variant_tier",
        "baseline_latency_sec",
        "variant_latency_sec",
        "variant_playbook_ids",
        "variant_semantic_risk_flags",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _csv_value(row.get(key)) for key in keys})


def _markdown_report(report: dict[str, Any]) -> str:
    summary = report.get("summary", {})
    lines = [
        "# Data Run Comparison",
        "",
        f"Baseline: `{report.get('baseline_name')}`",
        f"Variant: `{report.get('variant_name')}`",
        "",
        f"- Baseline accuracy: `{float(summary.get('baseline_accuracy') or 0):.3f}`",
        f"- Variant accuracy: `{float(summary.get('variant_accuracy') or 0):.3f}`",
        f"- Accuracy delta: `{float(summary.get('accuracy_delta') or 0):+.3f}`",
        f"- Fixed: `{int(summary.get('fixed_count') or 0)}`",
        f"- Regressed: `{int(summary.get('regression_count') or 0)}`",
        f"- Net gain: `{int(summary.get('net_gain_count') or 0)}`",
        f"- Verdict: `{summary.get('verdict')}`",
        "",
        "## Runtime Deltas",
        "",
        f"- Avg latency delta sec: `{float(summary.get('avg_latency_delta_sec') or 0):+.2f}`",
        f"- Repair attempt rate: `{float(summary.get('baseline_repair_attempt_rate') or 0):.3f}` -> `{float(summary.get('variant_repair_attempt_rate') or 0):.3f}`",
        f"- Code success rate: `{float(summary.get('baseline_code_success_rate') or 0):.3f}` -> `{float(summary.get('variant_code_success_rate') or 0):.3f}`",
        f"- Independent verified rate: `{float(summary.get('baseline_independent_verified_rate') or 0):.3f}` -> `{float(summary.get('variant_independent_verified_rate') or 0):.3f}`",
        "",
        "## Regressions",
        "",
        "| problem_id | baseline | variant | target | baseline_basis | variant_basis | question |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in report.get("rows", []):
        if row.get("status") == "regressed":
            lines.append(_row_md(row))
    lines.extend(["", "## Fixes", "", "| problem_id | baseline | variant | target | baseline_basis | variant_basis | question |", "|---|---|---|---|---|---|---|"])
    for row in report.get("rows", []):
        if row.get("status") == "fixed":
            lines.append(_row_md(row))
    lines.extend(["", "## Counts", "", "```json", json.dumps(_compact_summary(summary), indent=2, ensure_ascii=False), "```", ""])
    return "\n".join(lines)


def _row_md(row: dict[str, Any]) -> str:
    return "| {problem_id} | {baseline} | {variant} | {target} | {baseline_basis} | {variant_basis} | {question} |".format(
        problem_id=_md(row.get("problem_id")),
        baseline=_md(row.get("baseline_answer")),
        variant=_md(row.get("variant_answer")),
        target=_md(row.get("target_answer")),
        baseline_basis=_md(row.get("baseline_basis")),
        variant_basis=_md(row.get("variant_basis")),
        question=_md(row.get("question")),
    )


def _compact_summary(summary: dict[str, Any]) -> dict[str, Any]:
    keys = [
        "baseline_basis_counts",
        "variant_basis_counts",
        "fixed_variant_basis_counts",
        "regressed_variant_basis_counts",
        "variant_semantic_risk_counts",
        "variant_playbook_frequency",
        "variant_task_type_counts",
    ]
    return {key: summary.get(key, {}) for key in keys}


def _counts(values) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        if value in {None, ""}:
            value = "none"
        counts[str(value)] = counts.get(str(value), 0) + 1
    return counts


def _avg(values) -> float:
    nums = [float(value) for value in values if value is not None]
    return sum(nums) / max(1, len(nums))


def _verdict(fixed_count: int, regression_count: int, correct_delta_count: int) -> str:
    if correct_delta_count > 0 and fixed_count > regression_count:
        return "positive"
    if correct_delta_count < 0 or regression_count > fixed_count:
        return "negative"
    return "neutral"


def _csv_value(value: Any) -> str:
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return "" if value is None else str(value)


def _md(value: Any) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ")[:220]
