from __future__ import annotations

import csv
import json
import re
from pathlib import Path


def write_data_problem_report(run_dir: str | Path, mode: str, state: dict) -> Path:
    out = Path(run_dir) / mode / "reports"
    out.mkdir(parents=True, exist_ok=True)
    safe_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(state.get("problem_id") or "unknown")).strip("_")
    path = out / f"{safe_id or 'unknown'}.md"
    text = f"""# Data Analysis Task {state.get('problem_id')}

Question: {state.get('question')}

Data files: {json.dumps(state.get('data_files', []), indent=2)}

Target answer: {state.get('target_answer')}

Final answer: {state.get('final_answer')}

Correct: {state.get('is_correct')}

Verified by executed code: {state.get('is_verified')}

## Data artifacts

{json.dumps(state.get('data_artifacts', []), indent=2, default=str)}

## Analysis code

```python
{state.get('analysis_code') or ''}
```

## Execution result

{json.dumps(state.get('execution_result', {}), indent=2, default=str)}

## Evidence reports

{json.dumps(state.get('evidence_reports', []), indent=2, default=str)}

## Raw model output

{state.get('raw_output') or ''}

## Trace

{json.dumps(state.get('trace_events', []), indent=2, default=str)}
"""
    path.write_text(text, encoding="utf-8")
    return path


def write_data_run_report(run_dir: str | Path, combined_metrics: dict, model_name: str, dataset_size: int) -> Path:
    run = Path(run_dir)
    run.mkdir(parents=True, exist_ok=True)
    rows = [{"mode": mode, **metrics} for mode, metrics in combined_metrics.items()]
    if rows:
        keys = sorted({key for row in rows for key in row})
        with (run / "ablation_table.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(rows)
    lines = [
        "# Data Analysis Benchmark Report",
        "",
        f"Model: `{model_name}`",
        f"Dataset size: `{dataset_size}`",
        "",
        "| mode | accuracy | verified_accuracy | code_success | evidence_supported | avg_tool_calls |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('accuracy') or 0):.3f} | {float(row.get('verified_accuracy') or 0):.3f} | "
            f"{float(row.get('code_execution_success_rate') or 0):.3f} | {float(row.get('evidence_supported_answer_rate') or 0):.3f} | "
            f"{float(row.get('avg_tool_calls') or 0):.2f} |"
        )
    lines.extend([
        "",
        "This report evaluates closed-form CSV/data-analysis tasks. Targets are used only for post-hoc scoring.",
    ])
    (run / "ablation_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (run / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return run / "report.md"
