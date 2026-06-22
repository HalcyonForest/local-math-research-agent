#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from langgraph_math_research_agent.data_analysis.run_compare import (
    compare_prediction_runs,
    load_predictions,
    write_comparison_report,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare saved data-analysis predictions without running an LLM.")
    parser.add_argument("--baseline", required=True, help="Path to baseline predictions.jsonl.")
    parser.add_argument("--baseline-name", default="baseline")
    parser.add_argument(
        "--variant",
        action="append",
        required=True,
        help="Variant as name:/path/to/predictions.jsonl or plain /path/to/predictions.jsonl. Repeatable.",
    )
    parser.add_argument("--output-dir", required=True, help="Directory for comparison reports.")
    args = parser.parse_args()

    baseline = load_predictions(args.baseline)
    output_root = Path(args.output_dir).expanduser()
    output_root.mkdir(parents=True, exist_ok=True)
    combined: dict[str, dict] = {}

    for raw_variant in args.variant:
        variant_name, variant_path = _parse_variant(raw_variant)
        variant = load_predictions(variant_path)
        report = compare_prediction_runs(
            baseline,
            variant,
            baseline_name=args.baseline_name,
            variant_name=variant_name,
        )
        write_comparison_report(report, output_root / variant_name)
        combined[variant_name] = report["summary"]
        summary = report["summary"]
        print(
            "{name}: baseline={base:.3f} variant={variant:.3f} delta={delta:+.3f} "
            "fixed={fixed} regressed={regressed} verdict={verdict}".format(
                name=variant_name,
                base=float(summary.get("baseline_accuracy") or 0),
                variant=float(summary.get("variant_accuracy") or 0),
                delta=float(summary.get("accuracy_delta") or 0),
                fixed=int(summary.get("fixed_count") or 0),
                regressed=int(summary.get("regression_count") or 0),
                verdict=summary.get("verdict"),
            )
        )

    (output_root / "summary.json").write_text(json.dumps(combined, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_summary_md(combined, output_root / "summary.md")
    print(f"wrote {output_root.resolve()}")
    return 0


def _parse_variant(raw: str) -> tuple[str, str]:
    if ":" in raw:
        name, path = raw.split(":", 1)
        return _safe_name(name), path
    path = Path(raw)
    mode_name = path.parent.name if path.name == "predictions.jsonl" else path.stem
    return _safe_name(mode_name), raw


def _safe_name(name: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in name.strip())
    return cleaned or "variant"


def _write_summary_md(combined: dict[str, dict], path: Path) -> None:
    lines = [
        "# Data Run Comparison Summary",
        "",
        "| variant | baseline_acc | variant_acc | delta | fixed | regressed | latency_delta_sec | verdict |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for name, summary in combined.items():
        lines.append(
            f"| {name} | {float(summary.get('baseline_accuracy') or 0):.3f} | "
            f"{float(summary.get('variant_accuracy') or 0):.3f} | "
            f"{float(summary.get('accuracy_delta') or 0):+.3f} | "
            f"{int(summary.get('fixed_count') or 0)} | "
            f"{int(summary.get('regression_count') or 0)} | "
            f"{float(summary.get('avg_latency_delta_sec') or 0):+.2f} | "
            f"{summary.get('verdict')} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
