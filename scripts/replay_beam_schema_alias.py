#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from langgraph_math_research_agent.data_analysis.artifacts import build_dataset_artifacts
from langgraph_math_research_agent.data_analysis.code_runner import run_python_code
from langgraph_math_research_agent.data_analysis.runtime import (
    _beam_candidate_is_valid,
    _beam_code_schema_grounding_issues,
    _canonicalize_beam_code_columns,
    _select_beam_answer,
    normalize_data_final_answer,
)
from langgraph_math_research_agent.data_analysis.scoring import (
    data_answers_equivalent,
    normalize_data_answer,
    score_data_prediction,
)
from langgraph_math_research_agent.data_analysis.semantic_checks import build_semantic_risk_report


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Offline replay for saved beam candidates that were pruned by schema grounding. "
            "This does not call the model; targets are used only for post-hoc report accounting."
        )
    )
    parser.add_argument("--predictions", required=True, help="Path to a beam-mode predictions.jsonl file.")
    parser.add_argument("--output-json", help="Optional path for machine-readable replay report.")
    parser.add_argument("--output-md", help="Optional path for Markdown replay report.")
    parser.add_argument("--timeout-sec", type=int, default=4, help="Per-candidate Python execution timeout.")
    args = parser.parse_args()

    predictions_path = Path(args.predictions).expanduser()
    rows = _load_jsonl(predictions_path)
    report = replay_predictions(rows, timeout_sec=args.timeout_sec)
    _print_summary(report)

    if args.output_json:
        output_json = Path(args.output_json).expanduser()
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.output_md:
        output_md = Path(args.output_md).expanduser()
        output_md.parent.mkdir(parents=True, exist_ok=True)
        output_md.write_text(_render_markdown(report, predictions_path), encoding="utf-8")
    return 0


def replay_predictions(rows: list[dict[str, Any]], *, timeout_sec: int) -> dict[str, Any]:
    summary: Counter[str] = Counter()
    issue_counts: Counter[str] = Counter()
    rewrite_counts: Counter[str] = Counter()
    newly_executable: list[dict[str, Any]] = []
    changed_selections: list[dict[str, Any]] = []
    still_failed: list[dict[str, Any]] = []
    still_schema: list[dict[str, Any]] = []

    old_correct_count = sum(1 for row in rows if bool(row.get("is_correct")))
    simulated_correct_count = old_correct_count

    for row in rows:
        artifacts = _artifacts_for_row(row)
        replayed_results: list[dict[str, Any]] = []
        row_replayed = False

        for result in row.get("beam_results") or []:
            replayed = dict(result)
            if result.get("status") == "schema_grounding_error" or result.get("schema_grounding_issues"):
                summary["schema_error_candidates"] += 1
                for issue in result.get("schema_grounding_issues") or []:
                    issue_counts[str(issue)] += 1

                rewritten, rewrites = _canonicalize_beam_code_columns(
                    result.get("original_code") or result.get("code"),
                    artifacts,
                )
                if rewrites:
                    row_replayed = True
                    summary["rewritten_candidates"] += 1
                    for rewrite in rewrites:
                        rewrite_counts[f"{rewrite.get('from')}->{rewrite.get('to')}"] += 1
                    replayed = _replay_candidate(
                        row=row,
                        result=result,
                        rewritten_code=rewritten,
                        rewrites=rewrites,
                        artifacts=artifacts,
                        timeout_sec=timeout_sec,
                        summary=summary,
                        newly_executable=newly_executable,
                        still_failed=still_failed,
                        still_schema=still_schema,
                    )
                else:
                    summary["schema_error_no_rewrite"] += 1
            replayed_results.append(replayed)

        if not row_replayed:
            continue

        selection = _simulate_selection(row, replayed_results)
        old_answer = row.get("final_answer")
        new_answer = selection.get("selected_answer")
        old_correct = bool(score_data_prediction(old_answer, row.get("target_answer")).get("is_correct"))
        new_correct = bool(score_data_prediction(new_answer, row.get("target_answer")).get("is_correct"))

        if old_correct != new_correct:
            simulated_correct_count += 1 if new_correct else -1

        if _answers_changed(old_answer, new_answer):
            change = {
                "problem_id": row.get("problem_id"),
                "question": row.get("question"),
                "old_answer": old_answer,
                "new_answer": new_answer,
                "target": row.get("target_answer"),
                "old_correct": old_correct,
                "new_correct": new_correct,
                "old_basis": row.get("evidence_selection_basis"),
                "new_basis": selection.get("selection_basis"),
                "reason": selection.get("reason"),
                "winning_group_size": selection.get("winning_group_size"),
                "valid_candidate_count": selection.get("valid_candidate_count"),
            }
            changed_selections.append(change)
            if not old_correct and new_correct:
                summary["replay_true_fixes_vs_old_final"] += 1
            elif old_correct and not new_correct:
                summary["replay_regressions_vs_old_final"] += 1
            else:
                summary["replay_changed_wrong_to_wrong"] += 1

    summary["num_examples"] = len(rows)
    summary["old_correct_count"] = old_correct_count
    summary["simulated_correct_count"] = simulated_correct_count
    summary["old_accuracy"] = old_correct_count / len(rows) if rows else 0.0
    summary["simulated_accuracy"] = simulated_correct_count / len(rows) if rows else 0.0
    summary["simulated_accuracy_delta"] = summary["simulated_accuracy"] - summary["old_accuracy"]

    return {
        "summary": dict(summary),
        "schema_issue_counts": dict(issue_counts),
        "schema_rewrite_counts": dict(rewrite_counts),
        "changed_selections": changed_selections,
        "newly_executable_candidates": newly_executable,
        "still_failed_after_rewrite": still_failed,
        "still_schema_after_rewrite": still_schema,
        "warning": (
            "Offline replay reuses saved model-generated beam code and post-hoc targets. "
            "It estimates whether a code/runtime patch is worth a live eval; it is not a benchmark claim."
        ),
    }


def _replay_candidate(
    *,
    row: dict[str, Any],
    result: dict[str, Any],
    rewritten_code: str | None,
    rewrites: list[dict[str, str]],
    artifacts: list[dict[str, Any]],
    timeout_sec: int,
    summary: Counter[str],
    newly_executable: list[dict[str, Any]],
    still_failed: list[dict[str, Any]],
    still_schema: list[dict[str, Any]],
) -> dict[str, Any]:
    replayed = dict(result)
    replayed["replay_original_status"] = result.get("status")
    replayed["replay_original_valid"] = result.get("valid")
    replayed["schema_grounding_rewrites"] = rewrites
    replayed["schema_grounding_issues_after_rewrite"] = _beam_code_schema_grounding_issues(rewritten_code, artifacts)
    replayed["original_code"] = result.get("original_code") or result.get("code")
    replayed["code"] = rewritten_code

    if replayed["schema_grounding_issues_after_rewrite"]:
        summary["still_schema_after_rewrite"] += 1
        still_schema.append(
            {
                "problem_id": row.get("problem_id"),
                "candidate_id": result.get("candidate_id"),
                "issues": replayed["schema_grounding_issues_after_rewrite"],
            }
        )
        return replayed

    execution = run_python_code(rewritten_code or "", timeout_sec=timeout_sec, cwd=Path.cwd())
    validation = normalize_data_final_answer(
        row.get("question") or "",
        execution.get("answer"),
        row.get("expected_answer_type"),
    )
    execution["answer"] = validation.get("answer")
    risk_report = build_semantic_risk_report(
        question=row.get("question") or "",
        expected_answer_type=row.get("expected_answer_type") or "category",
        primary_code=rewritten_code,
        primary_result=execution,
        evidence_basis="executed_primary_code" if execution.get("status") == "passed" else "llm_or_failed_code",
        data_artifacts=artifacts,
    ).to_dict()
    replayed.update(
        {
            "status": execution.get("status"),
            "answer": execution.get("answer"),
            "validation": validation,
            "semantic_risk_report": risk_report,
            "valid": _beam_candidate_is_valid(execution, validation, risk_report),
            "stdout": execution.get("stdout", ""),
            "stderr": execution.get("stderr", ""),
            "returncode": execution.get("returncode"),
        }
    )

    if execution.get("status") == "passed":
        summary["newly_executable_after_rewrite"] += 1
        if replayed["valid"]:
            summary["newly_valid_after_rewrite"] += 1
        newly_executable.append(
            {
                "problem_id": row.get("problem_id"),
                "candidate_id": result.get("candidate_id"),
                "answer": execution.get("answer"),
                "target": row.get("target_answer"),
                "valid": replayed["valid"],
                "mismatch_reason": validation.get("mismatch_reason"),
                "risk_flags": risk_report.get("flags", []),
                "rewrites": rewrites,
            }
        )
    else:
        summary["still_failed_after_rewrite"] += 1
        still_failed.append(
            {
                "problem_id": row.get("problem_id"),
                "candidate_id": result.get("candidate_id"),
                "status": execution.get("status"),
                "stderr": str(execution.get("stderr") or "")[:500],
                "rewrites": rewrites,
            }
        )
    return replayed


def _simulate_selection(row: dict[str, Any], replayed_results: list[dict[str, Any]]) -> dict[str, Any]:
    portfolio = row.get("portfolio_selection") or {}
    return _select_beam_answer(
        question=row.get("question") or "",
        expected_answer_type=row.get("expected_answer_type") or "category",
        runtime_answer=row.get("beam_previous_answer"),
        runtime_basis=portfolio.get("selection_basis") or row.get("beam_selection_basis") or row.get("evidence_selection_basis"),
        runtime_tier=portfolio.get("evidence_tier") or row.get("evidence_tier"),
        selected_evidence_ids=portfolio.get("selected_evidence_ids") or [],
        rejected_evidence_ids=portfolio.get("rejected_evidence_ids") or [],
        compiler_selection=row.get("compiler_selection") or {},
        beam_results=replayed_results,
        semantic_risk_report=row.get("semantic_risk_report") or {},
        attempted=True,
        trigger_reason=row.get("beam_trigger_reason") or "offline_replay",
    )


def _artifacts_for_row(row: dict[str, Any]) -> list[dict[str, Any]]:
    paths = [Path(item).expanduser() for item in row.get("data_files") or []]
    existing = [path for path in paths if path.exists()]
    return build_dataset_artifacts(existing) if existing else []


def _answers_changed(left: Any, right: Any) -> bool:
    if left is None and right is None:
        return False
    if normalize_data_answer(left) == normalize_data_answer(right):
        return False
    return not data_answers_equivalent(left, right)


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _print_summary(report: dict[str, Any]) -> None:
    summary = report["summary"]
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    if report["changed_selections"]:
        print("\nchanged selections:")
        for item in report["changed_selections"]:
            print(
                "{problem_id}: {old_answer!r} -> {new_answer!r}; target={target!r}; "
                "old_correct={old_correct}; new_correct={new_correct}; basis={new_basis}".format(**item)
            )


def _render_markdown(report: dict[str, Any], predictions_path: Path) -> str:
    summary = report["summary"]
    lines = [
        "# Beam Schema Alias Replay",
        "",
        f"Predictions: `{predictions_path}`",
        "",
        "> Offline replay. This report reuses saved model-generated beam code and uses targets only for post-hoc accounting. It is not a benchmark claim.",
        "",
        "## Summary",
        "",
        "| metric | value |",
        "|---|---:|",
    ]
    for key in [
        "num_examples",
        "schema_error_candidates",
        "rewritten_candidates",
        "newly_executable_after_rewrite",
        "newly_valid_after_rewrite",
        "still_failed_after_rewrite",
        "replay_true_fixes_vs_old_final",
        "replay_regressions_vs_old_final",
        "old_correct_count",
        "simulated_correct_count",
        "old_accuracy",
        "simulated_accuracy",
        "simulated_accuracy_delta",
    ]:
        value = summary.get(key, 0)
        if isinstance(value, float):
            value = f"{value:.3f}"
        lines.append(f"| `{key}` | {value} |")

    lines.extend(["", "## Changed Selections", "", "| task | old | replay | target | old_correct | replay_correct | basis |", "|---|---|---|---|---:|---:|---|"])
    for item in report["changed_selections"]:
        lines.append(
            f"| `{item.get('problem_id')}` | `{item.get('old_answer')}` | `{item.get('new_answer')}` | "
            f"`{item.get('target')}` | {item.get('old_correct')} | {item.get('new_correct')} | `{item.get('new_basis')}` |"
        )

    lines.extend(["", "## Top Rewrites", "", "| rewrite | count |", "|---|---:|"])
    for rewrite, count in sorted(report["schema_rewrite_counts"].items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"| `{rewrite}` | {count} |")

    lines.extend(["", "## Still Failed After Rewrite", "", "| task | candidate | status | stderr |", "|---|---|---|---|"])
    for item in report["still_failed_after_rewrite"]:
        stderr = str(item.get("stderr") or "").replace("|", "\\|").replace("\n", " ")[:180]
        lines.append(f"| `{item.get('problem_id')}` | `{item.get('candidate_id')}` | `{item.get('status')}` | {stderr} |")

    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
