#!/usr/bin/env python
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from langgraph_math_research_agent.data_analysis.scoring import score_data_prediction


@dataclass(frozen=True)
class ReplayPolicy:
    policy_id: str
    description: str
    apply: Callable[[dict[str, Any]], tuple[Any, str]]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Replay target-free data-analysis answer-selection policies over saved predictions. "
            "Targets are used only after policy selection for post-hoc scoring."
        )
    )
    parser.add_argument("--predictions", required=True, help="Path to predictions.jsonl")
    parser.add_argument("--output-dir", required=True, help="Directory for replay report files")
    args = parser.parse_args()

    predictions_path = Path(args.predictions).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    rows = _load_jsonl(predictions_path)
    policies = [
        ReplayPolicy(
            "current_scoring",
            "Rescore existing final_answer with current scorer/normalization.",
            lambda row: (row.get("final_answer"), "existing_final_answer"),
        ),
        ReplayPolicy(
            "disable_fragile_clean_multisupport_beam_override",
            "If beam overrode clean multi-support via fragile_clean_multisupport, keep pre-beam runtime answer.",
            _disable_fragile_clean_multisupport_beam_override,
        ),
        ReplayPolicy(
            "disable_single_simple_critical_override",
            "If a single simple_alternate overrode critical/fragile evidence, keep pre-portfolio runtime answer.",
            _disable_single_simple_critical_override,
        ),
        ReplayPolicy(
            "disable_clean_beam_and_single_simple_critical",
            "Apply both guarded policies together.",
            _disable_clean_beam_and_single_simple_critical,
        ),
    ]

    summary = {
        "predictions": str(predictions_path),
        "num_examples": len(rows),
        "policies": [],
    }
    changed_rows: list[dict[str, Any]] = []
    for policy in policies:
        evaluated = [_evaluate_policy(row, policy) for row in rows]
        correct_count = sum(1 for item in evaluated if item["new_correct"])
        changed = [item for item in evaluated if item["changed"]]
        fixed = [item for item in changed if item["fixed"]]
        regressed = [item for item in changed if item["regressed"]]
        summary["policies"].append(
            {
                "policy_id": policy.policy_id,
                "description": policy.description,
                "accuracy": correct_count / max(1, len(evaluated)),
                "correct_count": correct_count,
                "changed_count": len(changed),
                "fixed_count": len(fixed),
                "regressed_count": len(regressed),
                "unchanged_correct_count": sum(1 for item in evaluated if not item["changed"] and item["new_correct"]),
                "unchanged_wrong_count": sum(1 for item in evaluated if not item["changed"] and not item["new_correct"]),
            }
        )
        for item in changed:
            changed_rows.append({"policy_id": policy.policy_id, **item})

    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_jsonl(output_dir / "changed_rows.jsonl", changed_rows)
    (output_dir / "summary.md").write_text(_format_markdown(summary, changed_rows), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


def _disable_fragile_clean_multisupport_beam_override(row: dict[str, Any]) -> tuple[Any, str]:
    if row.get("beam_overrode") and row.get("beam_selection_basis") == "beam_fragile_clean_multisupport_agree":
        previous = row.get("beam_previous_answer")
        if previous not in {None, ""}:
            return previous, "kept_pre_beam_answer"
    return row.get("final_answer"), "existing_final_answer"


def _disable_single_simple_critical_override(row: dict[str, Any]) -> tuple[Any, str]:
    if _is_single_simple_critical_override(row):
        previous = (row.get("portfolio_selection") or {}).get("previous_answer")
        if previous not in {None, ""}:
            return previous, "kept_pre_portfolio_answer"
    return row.get("final_answer"), "existing_final_answer"


def _disable_clean_beam_and_single_simple_critical(row: dict[str, Any]) -> tuple[Any, str]:
    answer, reason = _disable_fragile_clean_multisupport_beam_override(row)
    if reason != "existing_final_answer":
        return answer, reason
    return _disable_single_simple_critical_override(row)


def _is_single_simple_critical_override(row: dict[str, Any]) -> bool:
    if not row.get("portfolio_overrode"):
        return False
    if row.get("portfolio_selected_source") != "simple_alternate":
        return False
    return row.get("evidence_selection_basis") in {
        "portfolio_simple_semantic_repair",
        "portfolio_simple_fragile_repair",
    }


def _evaluate_policy(row: dict[str, Any], policy: ReplayPolicy) -> dict[str, Any]:
    old_answer = row.get("final_answer")
    new_answer, reason = policy.apply(row)
    target = row.get("target_answer")
    old_correct = bool(score_data_prediction(old_answer, target).get("is_correct"))
    new_correct = bool(score_data_prediction(new_answer, target).get("is_correct"))
    changed = str(old_answer) != str(new_answer)
    return {
        "problem_id": row.get("problem_id"),
        "question": row.get("question"),
        "target_answer": target,
        "old_answer": old_answer,
        "new_answer": new_answer,
        "policy_reason": reason,
        "changed": changed,
        "old_correct": old_correct,
        "new_correct": new_correct,
        "fixed": changed and (not old_correct) and new_correct,
        "regressed": changed and old_correct and (not new_correct),
        "old_basis": row.get("evidence_selection_basis"),
        "beam_basis": row.get("beam_selection_basis"),
        "portfolio_source": row.get("portfolio_selected_source"),
        "semantic_risk_flags": row.get("semantic_risk_flags", []),
    }


def _format_markdown(summary: dict[str, Any], changed_rows: list[dict[str, Any]]) -> str:
    lines = [
        "# Data Selector Policy Replay",
        "",
        f"Predictions: `{summary['predictions']}`",
        f"Examples: {summary['num_examples']}",
        "",
        "Targets are used only for post-hoc scoring after each target-free replay policy selects an answer.",
        "",
        "| policy | accuracy | correct | changed | fixed | regressed |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in summary["policies"]:
        lines.append(
            f"| `{row['policy_id']}` | {row['accuracy']:.3f} | {row['correct_count']} | "
            f"{row['changed_count']} | {row['fixed_count']} | {row['regressed_count']} |"
        )
    lines.extend(["", "## Changed Rows", ""])
    for row in changed_rows[:80]:
        status = "fixed" if row["fixed"] else "regressed" if row["regressed"] else "changed"
        lines.extend(
            [
                f"### `{row['policy_id']}` / `{row['problem_id']}` / {status}",
                "",
                f"- old: `{row['old_answer']}`",
                f"- new: `{row['new_answer']}`",
                f"- target: `{row['target_answer']}`",
                f"- old basis: `{row['old_basis']}`",
                f"- beam basis: `{row['beam_basis']}`",
                f"- portfolio source: `{row['portfolio_source']}`",
                f"- reason: `{row['policy_reason']}`",
                "",
            ]
        )
    return "\n".join(lines)


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
