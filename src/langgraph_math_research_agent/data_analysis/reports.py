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

Evidence tier: {state.get('evidence_tier')}

Evidence selection basis: {state.get('evidence_selection_basis')}

Correlated verification risk: {state.get('correlated_verification_risk')}

Semantic risk report: {json.dumps(state.get('semantic_risk_report', {}), indent=2, default=str)}

Portfolio selection: {json.dumps(state.get('portfolio_selection', {}), indent=2, default=str)}

Portfolio variant: {json.dumps(state.get('portfolio_variant_config', {}), indent=2, default=str)}

SQL verifier: {json.dumps(state.get('sql_verifier_result', {}), indent=2, default=str)}

Consensus selection: {json.dumps(state.get('consensus_selection', {}), indent=2, default=str)}

Beam repair selection: {json.dumps(state.get('beam_selection', {}), indent=2, default=str)}

Multi-support audit report: {json.dumps(state.get('multisupport_audit_report', {}), indent=2, default=str)}

Multi-support audit selection: {json.dumps(state.get('multisupport_audit_selection', {}), indent=2, default=str)}

Failed-only repair selection: {json.dumps(state.get('failed_only_repair_selection', {}), indent=2, default=str)}

Repair attempted: {state.get('repair_attempted')}

Repair success: {state.get('repair_success')}

Compiler selection: {json.dumps(state.get('compiler_selection', {}), indent=2, default=str)}

Expert card control: {(state.get('expert_card_retrieval') or {}).get('control', 'none')}

Expert card ids: {json.dumps([card.get('card_id') for card in (state.get('expert_card_retrieval') or {}).get('cards', [])])}

Task type report: {json.dumps(state.get('task_type_report', {}), indent=2, default=str)}

Playbook selection: {json.dumps(state.get('playbook_selection', {}), indent=2, default=str)}

Playbook obligation report: {json.dumps(state.get('playbook_obligation_report', {}), indent=2, default=str)}

Playbook repair triggered: {state.get('playbook_repair_triggered')}

Grounding probe: {json.dumps(state.get('grounding_probe', {}), indent=2, default=str)}

Step plan: {json.dumps(state.get('step_plan', {}), indent=2, default=str)}

Step outputs: {json.dumps(state.get('step_outputs', {}), indent=2, default=str)}

Step validation report: {json.dumps(state.get('step_validation_report', {}), indent=2, default=str)}

## Data artifacts

{json.dumps(state.get('data_artifacts', []), indent=2, default=str)}

## Analysis plan

{json.dumps(state.get('analysis_plan', {}), indent=2, default=str)}

## Compiler candidates

{json.dumps(state.get('compiler_candidates', []), indent=2, default=str)}

## Compiler results

{json.dumps(state.get('compiler_results', []), indent=2, default=str)}

## Expert card context

{state.get('expert_card_context') or ''}

## Playbook context

{state.get('playbook_context') or ''}

## Analysis code

```python
{state.get('analysis_code') or ''}
```

## Verification code

```python
{state.get('verification_code') or ''}
```

## Repair code

```python
{state.get('repair_code') or ''}
```

## Simple alternate code

```python
{state.get('simple_alternate_code') or ''}
```

## Execution result

{json.dumps(state.get('execution_result', {}), indent=2, default=str)}

## Verification result

{json.dumps(state.get('verification_result', {}), indent=2, default=str)}

## Repair output

{state.get('repair_raw_output') or ''}

## Simple alternate result

{json.dumps(state.get('simple_alternate_result', {}), indent=2, default=str)}

## Simple alternate output

{state.get('simple_alternate_raw_output') or ''}

## Consensus results

{json.dumps(state.get('consensus_results', []), indent=2, default=str)}

## Beam repair results

{json.dumps(state.get('beam_results', []), indent=2, default=str)}

## Hypothesis ledger

{json.dumps(state.get('hypothesis_ledger', []), indent=2, default=str)}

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
        "| mode | accuracy | evidence_supported_acc | executed_supported_acc | independent_verified_acc | code_success | evidence_supported_rate | avg_tool_calls | avg_latency_sec |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('accuracy') or 0):.3f} | {float(row.get('verified_accuracy') or 0):.3f} | "
            f"{float(row.get('executed_supported_accuracy') or 0):.3f} | {float(row.get('independent_verified_accuracy') or 0):.3f} | "
            f"{float(row.get('code_execution_success_rate') or 0):.3f} | {float(row.get('evidence_supported_answer_rate') or 0):.3f} | "
            f"{float(row.get('avg_tool_calls') or 0):.2f} | {float(row.get('avg_latency_sec') or 0):.3f} |"
        )
    lines.extend([
        "",
        "| mode | plan_rate | verification_rate | verification_pass | evidence_selection | repair_attempt | repair_success | correlated_verifications | avg_research_artifacts |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('analysis_plan_rate') or 0):.3f} | "
            f"{float(row.get('independent_verification_rate') or 0):.3f} | "
            f"{float(row.get('independent_verification_pass_rate') or 0):.3f} | "
            f"{float(row.get('evidence_selection_rate') or 0):.3f} | "
            f"{float(row.get('repair_attempt_rate') or 0):.3f} | "
            f"{float(row.get('repair_success_rate') or 0):.3f} | "
            f"{int(row.get('correlated_verification_count') or 0)} | "
            f"{float(row.get('avg_research_artifact_count') or 0):.2f} |"
        )
    lines.extend([
        "",
        "| mode | compiler_applicable | compiler_selected | compiler_success | compiler_supported_accuracy | avg_compiler_candidates |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('compiler_applicable_rate') or 0):.3f} | "
            f"{float(row.get('compiler_selection_rate') or 0):.3f} | "
            f"{float(row.get('compiler_execution_success_rate') or 0):.3f} | "
            f"{float(row.get('compiler_supported_accuracy') or 0):.3f} | "
            f"{float(row.get('avg_compiler_candidate_count') or 0):.2f} |"
        )
    lines.extend([
        "",
        "| mode | portfolio_overrides | portfolio_override_acc | portfolio_regressions | simple_alt_rate | simple_alt_success | avg_portfolio_candidates |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {int(row.get('portfolio_override_count') or 0)} | "
            f"{float(row.get('portfolio_override_accuracy') or 0):.3f} | "
            f"{int(row.get('portfolio_regression_count') or 0)} | "
            f"{float(row.get('simple_alternate_execution_rate') or 0):.3f} | "
            f"{float(row.get('simple_alternate_success_rate') or 0):.3f} | "
            f"{float(row.get('avg_portfolio_candidate_count') or 0):.2f} |"
        )
    lines.extend([
        "",
        "| mode | portfolio_variant | variant_overrides | variant_true_fixes | variant_regressions | variant_noops | sql_attempt | sql_agree |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {json.dumps(row.get('portfolio_variant_counts') or {})} | "
            f"{int(row.get('portfolio_variant_selected_count') or 0)} | "
            f"{int(row.get('portfolio_variant_true_fix_count') or 0)} | "
            f"{int(row.get('portfolio_variant_regression_count') or 0)} | "
            f"{int(row.get('portfolio_variant_noop_override_count') or 0)} | "
            f"{float(row.get('sql_verifier_attempt_rate') or 0):.3f} | "
            f"{float(row.get('sql_verifier_agreement_rate') or 0):.3f} |"
        )
    lines.extend([
        "",
        "| mode | consensus_attempt | consensus_selected | consensus_overrides | consensus_override_acc | consensus_true_fixes | consensus_regressions | avg_consensus_candidates |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('consensus_attempt_rate') or 0):.3f} | "
            f"{float(row.get('consensus_selection_rate') or 0):.3f} | "
            f"{int(row.get('consensus_override_count') or 0)} | "
            f"{float(row.get('consensus_override_accuracy') or 0):.3f} | "
            f"{int(row.get('consensus_true_fix_count') or 0)} | "
            f"{int(row.get('consensus_regression_count') or 0)} | "
            f"{float(row.get('avg_consensus_candidate_count') or 0):.2f} |"
        )
    lines.extend([
        "",
        "| mode | beam_attempt | beam_selected | beam_overrides | beam_override_acc | beam_true_fixes | beam_regressions | avg_beam_candidates |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('beam_attempt_rate') or 0):.3f} | "
            f"{float(row.get('beam_selection_rate') or 0):.3f} | "
            f"{int(row.get('beam_override_count') or 0)} | "
            f"{float(row.get('beam_override_accuracy') or 0):.3f} | "
            f"{int(row.get('beam_true_fix_count') or 0)} | "
            f"{int(row.get('beam_regression_count') or 0)} | "
            f"{float(row.get('avg_beam_candidate_count') or 0):.2f} |"
        )
    lines.extend([
        "",
        "| mode | multisupport_audit | high_risk | demotions | repair_trigger | repair_selected | true_fixes | regressions | remaining_wrong_multi |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('multisupport_audit_applicable_rate') or 0):.3f} | "
            f"{float(row.get('multisupport_audit_high_risk_rate') or 0):.3f} | "
            f"{float(row.get('multisupport_audit_demotion_rate') or 0):.3f} | "
            f"{float(row.get('multisupport_repair_trigger_rate') or 0):.3f} | "
            f"{int(row.get('multisupport_repair_selected_count') or 0)} | "
            f"{int(row.get('multisupport_audit_true_fix_count') or 0)} | "
            f"{int(row.get('multisupport_audit_regression_count') or 0)} | "
            f"{int(row.get('false_multisupport_remaining_count') or 0)} |"
        )
    lines.extend([
        "",
        "| mode | failed_only_attempt | failed_only_selected | failed_only_override_acc | failed_only_true_fixes | failed_only_regressions | failed_only_abstains |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('failed_only_repair_attempt_rate') or 0):.3f} | "
            f"{int(row.get('failed_only_repair_selected_count') or 0)} | "
            f"{float(row.get('failed_only_override_accuracy') or 0):.3f} | "
            f"{int(row.get('failed_only_true_fix_count') or 0)} | "
            f"{int(row.get('failed_only_regression_count') or 0)} | "
            f"{int(row.get('failed_only_abstain_count') or 0)} |"
        )
    lines.extend([
        "",
        "| mode | expert_injection | avg_expert_cards | avg_expert_chars |",
        "|---|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('expert_card_injection_rate') or 0):.3f} | "
            f"{float(row.get('avg_expert_card_count') or 0):.2f} | "
            f"{float(row.get('avg_expert_context_chars') or 0):.1f} |"
        )
    lines.extend([
        "",
        "| mode | playbook_selection | avg_playbook_chars | obligation_pass | playbook_repair |",
        "|---|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('playbook_selection_rate') or 0):.3f} | "
            f"{float(row.get('avg_playbook_context_chars') or 0):.1f} | "
            f"{float(row.get('playbook_obligation_pass_rate') or 0):.3f} | "
            f"{float(row.get('playbook_repair_rate') or 0):.3f} |"
        )
    lines.extend([
        "",
        "| mode | grounding_probe | step_plan | step_outputs | step_pass | step_critical | required_op | zero_row_warning |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['mode']} | {float(row.get('grounding_probe_rate') or 0):.3f} | "
            f"{float(row.get('step_plan_rate') or 0):.3f} | "
            f"{float(row.get('step_outputs_present_rate') or 0):.3f} | "
            f"{float(row.get('step_validation_pass_rate') or 0):.3f} | "
            f"{float(row.get('step_validation_critical_rate') or 0):.3f} | "
            f"{float(row.get('required_operation_pass_rate') or 0):.3f} | "
            f"{float(row.get('zero_row_filter_warning_rate') or 0):.3f} |"
        )
    lines.extend([
        "",
        "This report evaluates closed-form CSV/data-analysis tasks. Targets are used only for post-hoc scoring.",
    ])
    (run / "ablation_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (run / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return run / "report.md"
