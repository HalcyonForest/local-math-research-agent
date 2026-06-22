#!/usr/bin/env python
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from langgraph_math_research_agent.data_analysis.multisupport_audit import build_multisupport_audit_report


STRONG_BASES = {
    "primary_and_independent_verification_agree",
    "beam_runtime_agree",
    "beam_candidates_agree",
    "beam_fragile_clean_multisupport_agree",
    "compiler_and_runtime_agree",
}


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Analyze target-free multi-support audit capture over saved predictions. "
            "Targets/correctness are used only after audit classification for post-hoc reporting."
        )
    )
    parser.add_argument("--predictions", required=True, help="Path to predictions.jsonl")
    parser.add_argument("--output", "--output-dir", dest="output", required=True, help="Output report directory")
    parser.add_argument(
        "--enable-null-answer-risk",
        action="store_true",
        help="Enable v1.1 null-like strong-support risk flag during target-free audit replay.",
    )
    args = parser.parse_args()

    predictions_path = Path(args.predictions).expanduser().resolve()
    output_dir = Path(args.output).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    rows = _load_jsonl(predictions_path)
    audited = [_audit_row(row, enable_null_answer_risk=args.enable_null_answer_risk) for row in rows]
    strong = [item for item in audited if item["is_strong_support"]]
    wrong_strong = [item for item in strong if not item["is_correct"]]
    correct_strong = [item for item in strong if item["is_correct"]]
    wrong_captured = [item for item in wrong_strong if item["audit_high_risk"]]
    correct_flagged = [item for item in correct_strong if item["audit_high_risk"]]

    summary = {
        "predictions": str(predictions_path),
        "enable_null_answer_risk": args.enable_null_answer_risk,
        "num_examples": len(rows),
        "strong_support_count": len(strong),
        "wrong_strong_support_count": len(wrong_strong),
        "correct_strong_support_count": len(correct_strong),
        "wrong_strong_high_risk_count": len(wrong_captured),
        "correct_strong_high_risk_count": len(correct_flagged),
        "wrong_strong_capture_rate": len(wrong_captured) / max(1, len(wrong_strong)),
        "correct_strong_false_positive_rate": len(correct_flagged) / max(1, len(correct_strong)),
        "flag_counts": dict(Counter(flag for item in audited for flag in item["audit_flags"])),
        "high_risk_flag_counts": dict(Counter(flag for item in audited if item["audit_high_risk"] for flag in item["audit_flags"])),
        "risk_counts": dict(Counter(item["audit_risk_level"] for item in audited)),
        "acceptance_gate": {
            "capture_rate_at_least_0_20": len(wrong_captured) / max(1, len(wrong_strong)) >= 0.20,
            "false_positive_rate_at_most_0_20": len(correct_flagged) / max(1, len(correct_strong)) <= 0.20,
        },
    }
    summary["acceptance_gate"]["passed"] = all(summary["acceptance_gate"].values())

    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_jsonl(output_dir / "audited_rows.jsonl", audited)
    _write_jsonl(output_dir / "wrong_strong_high_risk_examples.jsonl", wrong_captured[:100])
    _write_jsonl(output_dir / "correct_strong_high_risk_examples.jsonl", correct_flagged[:100])
    (output_dir / "summary.md").write_text(_format_markdown(summary, wrong_captured, correct_flagged), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


def _audit_row(row: dict[str, Any], *, enable_null_answer_risk: bool = False) -> dict[str, Any]:
    report = build_multisupport_audit_report(
        question=str(row.get("question") or row.get("problem") or ""),
        expected_answer_type=str(row.get("expected_answer_type") or "category"),
        primary_code=row.get("analysis_code"),
        verification_code=row.get("verification_code"),
        final_answer=row.get("final_answer"),
        semantic_risk_report=row.get("semantic_risk_report") or {},
        compiler_selection=row.get("compiler_selection") or {},
        beam_selection=row.get("beam_selection") or {},
        data_artifacts=row.get("data_artifacts") or [],
        enable_null_answer_risk=enable_null_answer_risk,
    ).to_dict()
    basis = row.get("evidence_selection_basis")
    tier = row.get("evidence_tier")
    is_strong = tier == "multi_support" or basis in STRONG_BASES
    return {
        "problem_id": row.get("problem_id"),
        "question": row.get("question"),
        "target_answer": row.get("target_answer"),
        "final_answer": row.get("final_answer"),
        "is_correct": bool(row.get("is_correct")),
        "is_strong_support": is_strong,
        "evidence_selection_basis": basis,
        "evidence_tier": tier,
        "audit_risk_level": report["risk_level"],
        "audit_high_risk": report["risk_level"] in {"high", "critical"},
        "audit_flags": report["flags"],
        "audit_reasons": report["reasons"],
        "audit_report": report,
        "semantic_risk_flags": row.get("semantic_risk_flags", []),
        "beam_trigger_reason": row.get("beam_trigger_reason"),
        "beam_selection_basis": row.get("beam_selection_basis"),
        "portfolio_selected_source": row.get("portfolio_selected_source"),
    }


def _format_markdown(
    summary: dict[str, Any],
    wrong_captured: list[dict[str, Any]],
    correct_flagged: list[dict[str, Any]],
) -> str:
    gate = summary["acceptance_gate"]
    lines = [
        "# Multi-Support Audit Replay",
        "",
        f"Predictions: `{summary['predictions']}`",
        f"Null-answer risk enabled: `{summary['enable_null_answer_risk']}`",
        f"Examples: `{summary['num_examples']}`",
        "",
        "Targets/correctness are used only for post-hoc capture and false-positive reporting.",
        "",
        "| metric | value |",
        "|---|---:|",
        f"| strong support count | {summary['strong_support_count']} |",
        f"| wrong strong support count | {summary['wrong_strong_support_count']} |",
        f"| correct strong support count | {summary['correct_strong_support_count']} |",
        f"| wrong strong high-risk count | {summary['wrong_strong_high_risk_count']} |",
        f"| correct strong high-risk count | {summary['correct_strong_high_risk_count']} |",
        f"| wrong capture rate | {summary['wrong_strong_capture_rate']:.3f} |",
        f"| correct false-positive rate | {summary['correct_strong_false_positive_rate']:.3f} |",
        "",
        f"Acceptance gate passed: `{gate['passed']}`",
        "",
        "## Flag Counts",
        "",
        "```json",
        json.dumps(summary["flag_counts"], indent=2, ensure_ascii=False),
        "```",
        "",
        "## Wrong Strong-Support Examples Captured",
        "",
    ]
    lines.extend(_format_examples(wrong_captured[:25]))
    lines.extend(["", "## Correct Strong-Support Examples Flagged", ""])
    lines.extend(_format_examples(correct_flagged[:25]))
    return "\n".join(lines) + "\n"


def _format_examples(rows: list[dict[str, Any]]) -> list[str]:
    lines: list[str] = []
    for row in rows:
        lines.extend(
            [
                f"### `{row.get('problem_id')}`",
                "",
                f"- answer: `{row.get('final_answer')}`",
                f"- target: `{row.get('target_answer')}`",
                f"- basis: `{row.get('evidence_selection_basis')}` / `{row.get('evidence_tier')}`",
                f"- risk: `{row.get('audit_risk_level')}`",
                f"- flags: `{row.get('audit_flags')}`",
                "",
            ]
        )
    if not rows:
        lines.append("_No examples._")
    return lines


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
