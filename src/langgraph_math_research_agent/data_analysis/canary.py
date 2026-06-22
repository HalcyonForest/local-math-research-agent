from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from langgraph_math_research_agent.data_analysis.scoring import data_answers_equivalent, score_data_prediction


CANARY_CASES = [
    "boolean_answer_type_mismatch",
    "negated_boolean",
    "rounded_mean_precision",
    "case_sensitive_category",
    "no_op_override_accounting",
    "compiler_vs_simple_disagreement",
    "failed_runtime_valid_simple",
    "date_canonicalization",
    "unique_count_wrong_column",
    "unsupported_extra_filter",
]


def classify_canary_status(*, baseline_correct: bool, variant_correct: bool, applicable: bool = True) -> str:
    if not applicable:
        return "not_applicable"
    if not baseline_correct and variant_correct:
        return "fixed"
    if baseline_correct and not variant_correct:
        return "regressed"
    if baseline_correct and variant_correct:
        return "unchanged_correct"
    return "unchanged_wrong"


def load_prediction_jsonl(path: str | Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def run_canary_replay(
    baseline_predictions: list[dict[str, Any]],
    variant_predictions: list[dict[str, Any]],
    *,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    baseline_by_id = {str(row.get("problem_id")): row for row in baseline_predictions}
    variant_by_id = {str(row.get("problem_id")): row for row in variant_predictions}
    rows: list[dict[str, Any]] = []
    for problem_id in sorted(set(baseline_by_id) | set(variant_by_id)):
        baseline = baseline_by_id.get(problem_id)
        variant = variant_by_id.get(problem_id)
        if baseline is None or variant is None:
            rows.append(
                {
                    "case": "missing_prediction_pair",
                    "problem_id": problem_id,
                    "status": "regressed",
                    "reason": "Baseline or variant prediction missing.",
                }
            )
            continue
        case_names = detect_canary_cases(baseline, variant)
        if not case_names:
            continue
        target = variant.get("target_answer", baseline.get("target_answer"))
        baseline_correct = bool(score_data_prediction(baseline.get("final_answer"), target).get("is_correct"))
        variant_correct = bool(score_data_prediction(variant.get("final_answer"), target).get("is_correct"))
        for case_name in case_names:
            rows.append(
                {
                    "case": case_name,
                    "problem_id": problem_id,
                    "question": variant.get("question") or baseline.get("question"),
                    "status": classify_canary_status(
                        baseline_correct=baseline_correct,
                        variant_correct=variant_correct,
                        applicable=True,
                    ),
                    "baseline_answer": baseline.get("final_answer"),
                    "variant_answer": variant.get("final_answer"),
                    "target_answer": target,
                    "baseline_basis": baseline.get("evidence_selection_basis"),
                    "variant_basis": variant.get("evidence_selection_basis"),
                }
            )
    report = {"summary": summarize_canary_rows(rows), "cases": rows}
    if output_dir is not None:
        write_canary_report(report, output_dir)
    return report


def detect_canary_cases(baseline: dict[str, Any], variant: dict[str, Any]) -> list[str]:
    combined = [baseline, variant]
    cases: list[str] = []
    if any(row.get("expected_answer_type") == "boolean" and _has_type_mismatch(row) for row in combined):
        cases.append("boolean_answer_type_mismatch")
    if any(_question_has_negated_boolean(row.get("question") or "") for row in combined):
        cases.append("negated_boolean")
    if any(_has_flag(row, "rounded_mean") or _question_has_mean(row.get("question") or "") for row in combined):
        cases.append("rounded_mean_precision")
    if any(_has_flag(row, "case_sensitive_categorical_match") for row in combined):
        cases.append("case_sensitive_category")
    if any(_no_op_override(row) for row in combined):
        cases.append("no_op_override_accounting")
    if any(_compiler_simple_disagree(row) for row in combined):
        cases.append("compiler_vs_simple_disagreement")
    if any(_failed_runtime_valid_simple(row) for row in combined):
        cases.append("failed_runtime_valid_simple")
    if any(_question_has_date(row.get("question") or "") for row in combined):
        cases.append("date_canonicalization")
    if any("unique" in str(row.get("question") or "").lower() and not row.get("is_correct") for row in combined):
        cases.append("unique_count_wrong_column")
    if any(_has_flag(row, "unsupported_extra_filter") for row in combined):
        cases.append("unsupported_extra_filter")
    return [case for case in CANARY_CASES if case in set(cases)]


def summarize_canary_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for row in rows:
        status = str(row.get("status") or "unknown")
        counts[status] = counts.get(status, 0) + 1
    applicable = sum(count for status, count in counts.items() if status != "not_applicable")
    passed = counts.get("fixed", 0) + counts.get("unchanged_correct", 0)
    return {
        "canary_case_count": len(rows),
        "canary_pass_rate": passed / max(1, applicable),
        "fixed_count": counts.get("fixed", 0),
        "regressed_count": counts.get("regressed", 0),
        "unchanged_correct_count": counts.get("unchanged_correct", 0),
        "unchanged_wrong_count": counts.get("unchanged_wrong", 0),
        "not_applicable_count": counts.get("not_applicable", 0),
        "status_counts": counts,
        "note": "Canary replay is for regression prevention and is not a benchmark accuracy claim.",
    }


def write_canary_report(report: dict[str, Any], output_dir: str | Path) -> None:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "canary_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    summary = report.get("summary", {})
    lines = [
        "# Data Analysis Canary Replay",
        "",
        "This replay is for scaffold regression prevention. It is not a benchmark accuracy claim.",
        "",
        f"- Canary pass rate: `{float(summary.get('canary_pass_rate') or 0):.3f}`",
        f"- Fixed cases: `{int(summary.get('fixed_count') or 0)}`",
        f"- Regressed cases: `{int(summary.get('regressed_count') or 0)}`",
        f"- Unchanged correct: `{int(summary.get('unchanged_correct_count') or 0)}`",
        f"- Unchanged wrong: `{int(summary.get('unchanged_wrong_count') or 0)}`",
        "",
        "| case | problem_id | status | baseline | variant | target |",
        "|---|---|---|---|---|---|",
    ]
    for row in report.get("cases", []):
        lines.append(
            "| {case} | {problem_id} | {status} | {baseline} | {variant} | {target} |".format(
                case=_md(row.get("case")),
                problem_id=_md(row.get("problem_id")),
                status=_md(row.get("status")),
                baseline=_md(row.get("baseline_answer")),
                variant=_md(row.get("variant_answer")),
                target=_md(row.get("target_answer")),
            )
        )
    (out / "canary_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _has_type_mismatch(row: dict[str, Any]) -> bool:
    return bool(row.get("answer_type_mismatch")) or row.get("evidence_selection_basis") == "answer_type_mismatch"


def _has_flag(row: dict[str, Any], flag: str) -> bool:
    return flag in set(row.get("semantic_risk_flags") or [])


def _question_has_negated_boolean(question: str) -> bool:
    lower = question.lower()
    return bool(re.search(r"\b(is|are|was|were|does|do|did|has|have)\b", lower)) and bool(
        re.search(r"\bnot\b|n't\b|\bwithout\b|\bnon[-\s]", lower)
    )


def _question_has_mean(question: str) -> bool:
    lower = question.lower()
    return "average" in lower or "mean" in lower


def _question_has_date(question: str) -> bool:
    return bool(re.search(r"\b(date|day|month|year|midnight|noon|hour)\b", question.lower()))


def _no_op_override(row: dict[str, Any]) -> bool:
    selection = row.get("portfolio_selection") or {}
    if not selection.get("overrode"):
        return False
    return data_answers_equivalent(selection.get("previous_answer"), selection.get("selected_answer"))


def _compiler_simple_disagree(row: dict[str, Any]) -> bool:
    compiler = row.get("compiler_answer")
    simple = row.get("simple_alternate_answer")
    return compiler not in {None, ""} and simple not in {None, ""} and not data_answers_equivalent(compiler, simple)


def _failed_runtime_valid_simple(row: dict[str, Any]) -> bool:
    return (
        row.get("evidence_selection_basis") == "llm_or_failed_code"
        or row.get("code_execution_status") in {"failed", "timeout", "no_code"}
    ) and row.get("simple_alternate_execution_passed") is True


def _md(value: Any) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ")[:240]
