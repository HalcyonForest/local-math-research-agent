#!/usr/bin/env python
from __future__ import annotations

import argparse
from pathlib import Path

from langgraph_math_research_agent.data_analysis.canary import load_prediction_jsonl, run_canary_replay


def main() -> int:
    parser = argparse.ArgumentParser(description="Write a DataBench/data-analysis scaffold canary replay report.")
    parser.add_argument("--baseline-predictions", required=True, help="Path to baseline mode predictions.jsonl.")
    parser.add_argument("--variant-predictions", required=True, help="Path to variant mode predictions.jsonl.")
    parser.add_argument("--output-dir", required=True, help="Directory for canary_report.json and canary_report.md.")
    args = parser.parse_args()

    baseline = load_prediction_jsonl(args.baseline_predictions)
    variant = load_prediction_jsonl(args.variant_predictions)
    report = run_canary_replay(baseline, variant, output_dir=args.output_dir)
    summary = report["summary"]
    print(
        "canary_pass_rate={:.3f} fixed_count={} regressed_count={} case_count={}".format(
            float(summary.get("canary_pass_rate") or 0),
            int(summary.get("fixed_count") or 0),
            int(summary.get("regressed_count") or 0),
            int(summary.get("canary_case_count") or 0),
        )
    )
    print(f"wrote {Path(args.output_dir).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
