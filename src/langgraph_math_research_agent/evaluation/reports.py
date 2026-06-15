from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def write_problem_report(run_dir: str | Path, mode: str, state_or_result: dict) -> Path:
    out = Path(run_dir) / mode / "reports"
    out.mkdir(parents=True, exist_ok=True)
    problem_id = state_or_result.get("problem_id", "unknown")
    safe_problem_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(problem_id)).strip("_") or "unknown"
    path = out / f"{safe_problem_id}.md"
    text = f"""# Problem {problem_id}

Problem: {state_or_result.get('problem')}

Target answer: {state_or_result.get('target_answer')}

Final answer: {state_or_result.get('final_answer')}

Correct: {state_or_result.get('is_correct')}

Verified: {state_or_result.get('is_verified')}

Solved by: {state_or_result.get('solved_by')}

Finalization reason: {state_or_result.get('finalization_reason')}

Verifier blocked: {state_or_result.get('verifier_blocked')}

## Problem classification

{json.dumps(state_or_result.get('problem_classification', {}), indent=2, default=str)}

## Verification obligations

{json.dumps(state_or_result.get('verification_obligations', []), indent=2, default=str)}

## Strategy retrieval

Strategy applicable: {state_or_result.get('strategy_applicable')}

Selected strategy ids: {json.dumps(state_or_result.get('selected_strategy_ids', []), default=str)}

Strategy plan:

{json.dumps(state_or_result.get('strategy_orchestration_plan', {}), indent=2, default=str)}

Strategy context:

{state_or_result.get('strategy_context') or ''}

## Strategy protocols

Protocol applicable: {state_or_result.get('protocol_applicable')}

Selected protocol ids: {json.dumps(state_or_result.get('selected_protocol_ids', []), default=str)}

Protocol context:

{state_or_result.get('protocol_context') or ''}

Protocol executions:

{json.dumps(state_or_result.get('protocol_executions', []), indent=2, default=str)}

Protocol artifacts:

{json.dumps(state_or_result.get('protocol_artifacts', []), indent=2, default=str)}

## Pattern discovery

Pattern applicable: {state_or_result.get('pattern_applicable')}

Pattern route:

{json.dumps(state_or_result.get('pattern_route', {}), indent=2, default=str)}

Pattern context:

{state_or_result.get('pattern_context') or ''}

Pattern artifacts:

{json.dumps(state_or_result.get('pattern_artifacts', []), indent=2, default=str)}

Evidence reports:

{json.dumps(state_or_result.get('evidence_reports', []), indent=2, default=str)}

## Raw output

{state_or_result.get('raw_output') or ((state_or_result.get('candidate_answers') or [{}])[-1].get('text') if state_or_result.get('candidate_answers') else '')}

## LangGraph node trace

{json.dumps(state_or_result.get('trace_events', []), indent=2, default=str)}

## DAG summary

{json.dumps(state_or_result.get('research_dag', {}), indent=2, default=str)}

## Artifacts

{json.dumps(state_or_result.get('artifacts', []), indent=2, default=str)}

## Hypotheses

{json.dumps(state_or_result.get('hypotheses', []), indent=2, default=str)}

## Verifier results

{json.dumps(state_or_result.get('verifier_results', []), indent=2, default=str)}

## Candidate selection

{json.dumps(state_or_result.get('candidate_selection', {}), indent=2, default=str)}

## Candidate answers

{json.dumps(state_or_result.get('candidate_answers', []), indent=2, default=str)}
"""
    path.write_text(text, encoding="utf-8")
    return path


def write_run_report(run_dir: str | Path, combined_metrics: dict, model_name: str, dataset_size: int) -> Path:
    run = Path(run_dir)
    run.mkdir(parents=True, exist_ok=True)
    rows = []
    for mode, metrics in combined_metrics.items():
        row = {"mode": mode, **metrics}
        rows.append(row)
    csv_path = run / "ablation_table.csv"
    if rows:
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            fieldnames = sorted({key for row in rows for key in row})
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    md = ["# Ablation Report", "", f"Model: `{model_name}`", f"Dataset size: `{dataset_size}`", "", "| mode | accuracy | verified_accuracy | avg_llm_calls | avg_tool_calls |", "|---|---:|---:|---:|---:|"]
    for row in rows:
        md.append(f"| {row['mode']} | {row.get('accuracy', 0):.3f} | {row.get('verified_accuracy', 0):.3f} | {row.get('avg_llm_calls', 0):.2f} | {row.get('avg_tool_calls', 0):.2f} |")
    md_path = run / "ablation_table.md"
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    report_path = run / "report.md"
    report_path.write_text("\n".join(md) + "\n\nFixture results are deterministic smoke results, not benchmark claims.\n", encoding="utf-8")
    _plot_metric(run / "plots", rows, "accuracy")
    _plot_metric(run / "plots", rows, "verified_accuracy")
    _plot_metric(run / "plots", rows, "avg_tool_calls")
    _plot_metric(run / "plots", rows, "avg_latency_sec")
    _plot_metric(run / "plots", rows, "duplicate_attempt_rate")
    write_paired_mode_report(run)
    write_strategy_retrieval_audit(run, combined_metrics, model_name, dataset_size)
    write_strategy_protocol_audit(run, combined_metrics, model_name, dataset_size)
    write_adaptive_strategy_audit(run, combined_metrics, model_name, dataset_size)
    write_pattern_runtime_audit(run, combined_metrics, model_name, dataset_size)
    return report_path


def write_strategy_retrieval_audit(run_dir: str | Path, combined_metrics: dict, model_name: str, dataset_size: int) -> Path | None:
    run = Path(run_dir)
    strategy_modes = [
        "strategy_paradigms_only",
        "strategy_paradigms_minimal",
        "strategy_paradigms_names_only",
        "strategy_techniques_only",
        "strategy_all_no_tools",
        "strategy_all_with_tools",
        "strategy_all_with_repair",
        "random_strategy_cards",
        "wrong_domain_strategy_cards",
        "strategy_protocols_only",
        "strategy_protocols_with_tools",
        "random_strategy_protocols",
        "wrong_domain_strategy_protocols",
        "strategy_protocols_with_conservative_repair",
    ]
    if not any(mode in combined_metrics for mode in strategy_modes):
        return None
    lines = [
        "# Strategy Retrieval Audit",
        "",
        f"Model: `{model_name}`",
        f"Dataset size: `{dataset_size}`",
        "",
        "## Metrics",
        "",
        "| mode | accuracy | non_toolable_accuracy | strategy_non_toolable_accuracy | avg_cards | domain_match |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for mode, metrics in combined_metrics.items():
        lines.append(
            f"| {mode} | {float(metrics.get('accuracy') or 0):.3f} | {_fmt(metrics.get('non_toolable_accuracy'))} | "
            f"{_fmt(metrics.get('strategy_non_toolable_accuracy'))} | {float(metrics.get('avg_selected_strategy_count') or 0):.2f} | "
            f"{float(metrics.get('strategy_domain_match_rate') or 0):.3f} |"
        )
    lines.extend(["", "## Strategy Controls", ""])
    relevant = combined_metrics.get("strategy_all_no_tools", {})
    random = combined_metrics.get("random_strategy_cards", {})
    wrong = combined_metrics.get("wrong_domain_strategy_cards", {})
    if relevant and random:
        lines.append(f"- relevant vs random non-toolable delta: `{_delta(relevant.get('non_toolable_accuracy'), random.get('non_toolable_accuracy'))}`")
    if relevant and wrong:
        lines.append(f"- relevant vs wrong-domain non-toolable delta: `{_delta(relevant.get('non_toolable_accuracy'), wrong.get('non_toolable_accuracy'))}`")
    lines.extend(["", "## Top Strategy Frequencies", ""])
    for mode in strategy_modes:
        metrics = combined_metrics.get(mode)
        if not metrics:
            continue
        lines.append(f"### {mode}")
        freq = metrics.get("selected_strategy_frequency", {})
        if not freq:
            lines.append("- no strategy cards selected")
            continue
        for strategy_id, count in list(freq.items())[:12]:
            lines.append(f"- `{strategy_id}`: {count}")
    lines.extend([
        "",
        "## Interpretation Guardrails",
        "",
        "- Strategy gains should be interpreted only if relevant strategies beat random and wrong-domain controls.",
        "- Toolable and non-toolable splits are separated to avoid attributing deterministic tool gains to strategy retrieval.",
        "- Runtime graph uses no target answers; target-based scoring appears only in prediction/report generation after graph execution.",
    ])
    path = run / "strategy_retrieval_audit.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_strategy_protocol_audit(run_dir: str | Path, combined_metrics: dict, model_name: str, dataset_size: int) -> Path | None:
    run = Path(run_dir)
    protocol_modes = [
        "strategy_protocols_only",
        "strategy_protocols_with_tools",
        "random_strategy_protocols",
        "wrong_domain_strategy_protocols",
        "strategy_protocols_with_conservative_repair",
    ]
    if not any(mode in combined_metrics for mode in protocol_modes):
        return None
    lines = [
        "# Strategy Protocol Audit",
        "",
        f"Model: `{model_name}`",
        f"Dataset size: `{dataset_size}`",
        "",
        "Compared against text strategy run: `runs/strategy_qwen200_3b` when available.",
        "",
        "## Metrics",
        "",
        "| mode | accuracy | non_toolable_accuracy | protocol_non_toolable_accuracy | exec_rate | success_rate | avg_artifacts | protocol_selected |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for mode, metrics in combined_metrics.items():
        lines.append(
            f"| {mode} | {float(metrics.get('accuracy') or 0):.3f} | {_fmt(metrics.get('non_toolable_accuracy'))} | "
            f"{_fmt(metrics.get('protocol_non_toolable_accuracy'))} | {float(metrics.get('protocol_execution_rate') or 0):.3f} | "
            f"{float(metrics.get('protocol_success_rate') or 0):.3f} | {float(metrics.get('avg_protocol_artifact_count') or 0):.2f} | "
            f"{int(metrics.get('protocol_selected_count') or 0)} |"
        )
    relevant = combined_metrics.get("strategy_protocols_only", {})
    random = combined_metrics.get("random_strategy_protocols", {})
    wrong = combined_metrics.get("wrong_domain_strategy_protocols", {})
    with_tools = combined_metrics.get("strategy_protocols_with_tools", {})
    full_tools = combined_metrics.get("full_tools_no_repair", {})
    lines.extend(["", "## Controls", ""])
    if relevant and random:
        lines.append(f"- relevant protocol vs random non-toolable delta: `{_delta(relevant.get('non_toolable_accuracy'), random.get('non_toolable_accuracy'))}`")
    if relevant and wrong:
        lines.append(f"- relevant protocol vs wrong-domain non-toolable delta: `{_delta(relevant.get('non_toolable_accuracy'), wrong.get('non_toolable_accuracy'))}`")
    if with_tools and full_tools:
        lines.append(f"- protocol with tools vs full tools no repair non-toolable delta: `{_delta(with_tools.get('non_toolable_accuracy'), full_tools.get('non_toolable_accuracy'))}`")
    lines.extend(["", "## Selected Protocol Frequencies", ""])
    for mode in protocol_modes:
        metrics = combined_metrics.get(mode)
        if not metrics:
            continue
        lines.append(f"### {mode}")
        freq = metrics.get("selected_protocol_frequency", {})
        if not freq:
            lines.append("- no protocols selected")
            continue
        for protocol_id, count in list(freq.items())[:12]:
            lines.append(f"- `{protocol_id}`: {count}")
    lines.extend([
        "",
        "## Interpretation Guardrails",
        "",
        "- Protocol gains count as strategy-relevance evidence only if relevant protocols beat random and wrong-domain protocol controls.",
        "- Protocol support is target-free and weaker than runtime checker verification.",
        "- Target-based scoring is restricted to post-graph evaluation and reports.",
    ])
    path = run / "strategy_protocol_audit.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_adaptive_strategy_audit(run_dir: str | Path, combined_metrics: dict, model_name: str, dataset_size: int) -> Path | None:
    run = Path(run_dir)
    adaptive_modes = [
        "adaptive_tools_or_strategy",
        "adaptive_strategy_no_tools",
        "adaptive_random_strategy",
        "adaptive_wrong_domain_strategy",
        "adaptive_tools_or_minimal_strategy",
        "adaptive_random_minimal_strategy",
        "adaptive_wrong_domain_minimal_strategy",
        "adaptive_tools_or_strategy_names_only",
    ]
    if not any(mode in combined_metrics for mode in adaptive_modes):
        return None
    lines = [
        "# Adaptive Strategy Audit",
        "",
        f"Model: `{model_name}`",
        f"Dataset size: `{dataset_size}`",
        "",
        "Compared against prior strategy/protocol run: `runs/strategy_protocol_qwen200_3b_manual` when available.",
        "",
        "## Metrics",
        "",
        "| mode | accuracy | toolable | non_toolable | strategy_injection | avg_cards | route_counts |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for mode, metrics in combined_metrics.items():
        lines.append(
            f"| {mode} | {float(metrics.get('accuracy') or 0):.3f} | {_fmt(metrics.get('toolable_accuracy'))} | "
            f"{_fmt(metrics.get('non_toolable_accuracy'))} | {float(metrics.get('strategy_injection_rate') or 0):.3f} | "
            f"{float(metrics.get('avg_adaptive_strategy_count') or metrics.get('avg_selected_strategy_count') or 0):.2f} | "
            f"`{json.dumps(metrics.get('adaptive_route_counts', {}), sort_keys=True)}` |"
        )
    relevant = combined_metrics.get("adaptive_tools_or_strategy", {})
    minimal = combined_metrics.get("adaptive_tools_or_minimal_strategy", {})
    random = combined_metrics.get("adaptive_random_strategy", {})
    wrong = combined_metrics.get("adaptive_wrong_domain_strategy", {})
    random_minimal = combined_metrics.get("adaptive_random_minimal_strategy", {})
    wrong_minimal = combined_metrics.get("adaptive_wrong_domain_minimal_strategy", {})
    names_only = combined_metrics.get("adaptive_tools_or_strategy_names_only", {})
    full_tools = combined_metrics.get("full_tools_no_repair", {})
    paradigms = combined_metrics.get("strategy_paradigms_only", {})
    lines.extend(["", "## Controls", ""])
    if relevant and full_tools:
        lines.append(f"- adaptive vs tools-only overall delta: `{_delta(relevant.get('accuracy'), full_tools.get('accuracy'))}`")
        lines.append(f"- adaptive vs tools-only non-toolable delta: `{_delta(relevant.get('non_toolable_accuracy'), full_tools.get('non_toolable_accuracy'))}`")
    if relevant and paradigms:
        lines.append(f"- adaptive vs paradigms-only non-toolable delta: `{_delta(relevant.get('non_toolable_accuracy'), paradigms.get('non_toolable_accuracy'))}`")
    if relevant and random:
        lines.append(f"- relevant adaptive vs random adaptive delta: `{_delta(relevant.get('non_toolable_accuracy'), random.get('non_toolable_accuracy'))}`")
    if relevant and wrong:
        lines.append(f"- relevant adaptive vs wrong-domain adaptive delta: `{_delta(relevant.get('non_toolable_accuracy'), wrong.get('non_toolable_accuracy'))}`")
    if minimal and full_tools:
        lines.append(f"- minimal adaptive vs tools-only non-toolable delta: `{_delta(minimal.get('non_toolable_accuracy'), full_tools.get('non_toolable_accuracy'))}`")
    if minimal and random_minimal:
        lines.append(f"- minimal relevant vs minimal random non-toolable delta: `{_delta(minimal.get('non_toolable_accuracy'), random_minimal.get('non_toolable_accuracy'))}`")
    if minimal and wrong_minimal:
        lines.append(f"- minimal relevant vs minimal wrong-domain non-toolable delta: `{_delta(minimal.get('non_toolable_accuracy'), wrong_minimal.get('non_toolable_accuracy'))}`")
    if minimal and names_only:
        lines.append(f"- minimal adaptive vs names-only adaptive non-toolable delta: `{_delta(minimal.get('non_toolable_accuracy'), names_only.get('non_toolable_accuracy'))}`")
    lines.extend(["", "## Route Details", ""])
    for mode in adaptive_modes:
        metrics = combined_metrics.get(mode)
        if not metrics:
            continue
        lines.append(f"### {mode}")
        lines.append(f"- route counts: `{json.dumps(metrics.get('adaptive_route_counts', {}), sort_keys=True)}`")
        lines.append(f"- tool_first_accuracy: `{_fmt(metrics.get('tool_first_accuracy'))}`")
        lines.append(f"- strategy_first_accuracy: `{_fmt(metrics.get('strategy_first_accuracy'))}`")
        lines.append(f"- tool_then_strategy_accuracy: `{_fmt(metrics.get('tool_then_strategy_accuracy'))}`")
        lines.append(f"- direct_prompt_accuracy: `{_fmt(metrics.get('direct_prompt_accuracy'))}`")
    lines.extend([
        "",
        "## Interpretation Guardrails",
        "",
        "- Adaptive gains count as strategy evidence only if relevant adaptive routing beats random and wrong-domain adaptive controls.",
        "- Tool-first routes intentionally skip strategy context to avoid polluting deterministic tool solutions.",
        "- Strategy retrieval remains target-free; target scoring is post-graph only.",
    ])
    path = run / "adaptive_strategy_audit.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_pattern_runtime_audit(run_dir: str | Path, combined_metrics: dict, model_name: str, dataset_size: int) -> Path | None:
    run = Path(run_dir)
    pattern_modes = [
        "pattern_runtime_only",
        "adaptive_tools_or_pattern",
        "adaptive_tools_or_strategy_or_pattern",
        "strategy_plus_pattern_no_tools",
        "random_pattern_control",
    ]
    if not any(mode in combined_metrics for mode in pattern_modes):
        return None
    lines = [
        "# Pattern Runtime Audit",
        "",
        f"Model: `{model_name}`",
        f"Dataset size: `{dataset_size}`",
        "",
        "## Metrics",
        "",
        "| mode | accuracy | toolable | non_toolable | pattern_heavy | pattern_non_toolable | discovery_rate | avg_artifacts | context_chars | failure_rate |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for mode, metrics in combined_metrics.items():
        lines.append(
            f"| {mode} | {float(metrics.get('accuracy') or 0):.3f} | {_fmt(metrics.get('toolable_accuracy'))} | "
            f"{_fmt(metrics.get('non_toolable_accuracy'))} | {_fmt(metrics.get('pattern_heavy_accuracy'))} | "
            f"{_fmt(metrics.get('pattern_non_toolable_accuracy'))} | {float(metrics.get('pattern_discovery_rate') or 0):.3f} | "
            f"{float(metrics.get('avg_pattern_artifact_count') or 0):.2f} | {float(metrics.get('pattern_context_avg_chars') or 0):.1f} | "
            f"{float(metrics.get('pattern_failure_rate') or 0):.3f} |"
        )
    full_tools = combined_metrics.get("full_tools_no_repair", {})
    minimal = combined_metrics.get("adaptive_tools_or_minimal_strategy", {})
    pattern = combined_metrics.get("adaptive_tools_or_pattern", {})
    strategy_pattern = combined_metrics.get("adaptive_tools_or_strategy_or_pattern", {})
    lines.extend(["", "## Comparisons", ""])
    if pattern and full_tools:
        lines.append(f"- adaptive tools+pattern vs tools-only non-toolable delta: `{_delta(pattern.get('non_toolable_accuracy'), full_tools.get('non_toolable_accuracy'))}`")
    if strategy_pattern and minimal:
        lines.append(f"- strategy+pattern vs minimal strategy non-toolable delta: `{_delta(strategy_pattern.get('non_toolable_accuracy'), minimal.get('non_toolable_accuracy'))}`")
    lines.extend([
        "",
        "## Interpretation Guardrails",
        "",
        "- Pattern gains count only if pattern modes improve relevant pattern-heavy or non-toolable splits.",
        "- Pattern artifacts are target-free hypotheses, not proofs.",
        "- Target-based scoring is post-graph only.",
    ])
    path = run / "pattern_runtime_audit.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_paired_mode_report(run_dir: str | Path, baseline_mode: str = "python_tool", full_mode: str = "full_tools_direct_repair") -> Path | None:
    run = Path(run_dir)
    baseline_path = run / baseline_mode / "predictions.jsonl"
    full_path = run / full_mode / "predictions.jsonl"
    if not baseline_path.exists() or not full_path.exists():
        return None
    baseline = _load_predictions(baseline_path)
    full = _load_predictions(full_path)
    problem_ids = sorted(set(baseline) & set(full))
    wins = []
    losses = []
    both_correct = []
    both_wrong = []
    for problem_id in problem_ids:
        base_correct = bool(baseline[problem_id].get("is_correct"))
        full_correct = bool(full[problem_id].get("is_correct"))
        if full_correct and not base_correct:
            wins.append(problem_id)
        elif base_correct and not full_correct:
            losses.append(problem_id)
        elif full_correct and base_correct:
            both_correct.append(problem_id)
        else:
            both_wrong.append(problem_id)
    lines = [
        f"# Paired Comparison: {baseline_mode} vs {full_mode}",
        "",
        f"Problems compared: `{len(problem_ids)}`",
        "",
        f"- `{baseline_mode}` correct: `{sum(1 for p in problem_ids if baseline[p].get('is_correct'))}`",
        f"- `{full_mode}` correct: `{sum(1 for p in problem_ids if full[p].get('is_correct'))}`",
        f"- full wins over baseline: `{len(wins)}`",
        f"- full losses to baseline: `{len(losses)}`",
        f"- both correct: `{len(both_correct)}`",
        f"- both wrong: `{len(both_wrong)}`",
        f"- net gain: `{len(wins) - len(losses)}`",
        "",
        "## Full Wins",
        "",
        *[f"- `{problem_id}`" for problem_id in wins],
        "",
        "## Full Losses",
        "",
        *[f"- `{problem_id}`" for problem_id in losses],
        "",
        "## Answer Comparison",
        "",
        "| problem_id | baseline_answer | baseline_correct | full_answer | full_correct | selection_basis | evidence | verified_by | checker_failures | selected_candidate_id |",
        "|---|---|---:|---|---:|---|---:|---|---|---|",
    ]
    for problem_id in problem_ids:
        base = baseline[problem_id]
        row = full[problem_id]
        lines.append(
            "| {problem_id} | {base_answer} | {base_correct} | {full_answer} | {full_correct} | {basis} | {evidence} | {verified_by} | {checker_failures} | {candidate_id} |".format(
                problem_id=problem_id,
                base_answer=_md_cell(base.get("final_answer")),
                base_correct=bool(base.get("is_correct")),
                full_answer=_md_cell(row.get("final_answer")),
                full_correct=bool(row.get("is_correct")),
                basis=_md_cell(row.get("selection_basis")),
                evidence=f"{float(row.get('selected_evidence_score') or 0.0):.2f}",
                verified_by=_md_cell(",".join(row.get("selected_runtime_verified_by", []) or [])),
                checker_failures=_md_cell(",".join(row.get("checker_failure_reasons", []) or [])),
                candidate_id=_md_cell(row.get("selected_candidate_id")),
            )
        )
    path = run / f"paired_{baseline_mode}_vs_full_direct_repair.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _load_predictions(path: Path) -> dict[str, dict]:
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            rows[str(row.get("problem_id"))] = row
    return rows


def _md_cell(value) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _fmt(value) -> str:
    return "n/a" if value is None else f"{float(value):.3f}"


def _delta(a, b) -> str:
    if a is None or b is None:
        return "n/a"
    return f"{float(a) - float(b):+.3f}"


def _plot_metric(plot_dir: Path, rows: list[dict], key: str) -> None:
    plot_dir.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    plt.figure(figsize=(7, 4))
    plt.bar([r["mode"] for r in rows], [float(r.get(key, 0) or 0) for r in rows])
    plt.xticks(rotation=20, ha="right")
    plt.title(key)
    plt.tight_layout()
    plt.savefig(plot_dir / f"{key}.png")
    plt.close()
