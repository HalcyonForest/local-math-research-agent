from __future__ import annotations

import json
import time
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

from langgraph_math_research_agent.baselines.bare import run_bare
from langgraph_math_research_agent.baselines.python_tool import run_python_tool_baseline
from langgraph_math_research_agent.baselines.strong_prompt import run_strong_prompt
from langgraph_math_research_agent.config import HarnessConfig
from langgraph_math_research_agent.data_analysis.runtime import DATA_MODES, run_data_ablation, run_data_mode
from langgraph_math_research_agent.evaluation.datasets import load_jsonl_dataset
from langgraph_math_research_agent.evaluation.metrics import aggregate_metrics
from langgraph_math_research_agent.evaluation.reports import write_problem_report, write_run_report
from langgraph_math_research_agent.evaluation.scorers import score_prediction
from langgraph_math_research_agent.graph.build_graph import build_graph
from langgraph_math_research_agent.graph.problem_classifier import classify_problem
from langgraph_math_research_agent.graph.state import make_initial_state
from langgraph_math_research_agent.tracing.trace_writer import append_jsonl, write_json
from langgraph_math_research_agent.tools.math_tool_planner import plan_math_tools
from langgraph_math_research_agent.verification.answer_extractor import extract_answer, normalize_answer
from langgraph_math_research_agent.verification.obligations import build_obligations
from langgraph_math_research_agent.verification.verifier_gates import final_gate_passed, verify_candidate

try:
    from tqdm.auto import tqdm
except Exception:  # pragma: no cover - fallback for minimal installs
    tqdm = None


CORE_MODES = ["bare", "strong_prompt", "python_tool", "full_langgraph_harness"]
CONTRIBUTION_MODES = [
    "full_no_tools",
    "full_tools_no_repair",
    "full_tools_direct_repair",
    "full_tools_repair_critic",
    "full_all",
]
STRATEGY_MODES = [
    "strategy_paradigms_only",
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
    "adaptive_tools_or_strategy",
    "adaptive_strategy_no_tools",
    "adaptive_random_strategy",
    "adaptive_wrong_domain_strategy",
    "strategy_paradigms_minimal",
    "strategy_paradigms_names_only",
    "adaptive_tools_or_minimal_strategy",
    "adaptive_random_minimal_strategy",
    "adaptive_wrong_domain_minimal_strategy",
    "adaptive_tools_or_strategy_names_only",
    "pattern_runtime_only",
    "adaptive_tools_or_pattern",
    "adaptive_tools_or_strategy_or_pattern",
    "strategy_plus_pattern_no_tools",
    "random_pattern_control",
]
MODES = [*CORE_MODES, *CONTRIBUTION_MODES, *STRATEGY_MODES, *DATA_MODES]
GRAPH_MODES = {"full_langgraph_harness", *CONTRIBUTION_MODES, *STRATEGY_MODES}


def run_mode(mode: str, model, cfg: HarnessConfig, output_dir: str | Path) -> dict:
    if mode in DATA_MODES:
        return run_data_mode(mode, model, cfg, output_dir)
    effective_cfg = _cfg_for_mode(mode, cfg)
    examples = load_jsonl_dataset(cfg.dataset_path, cfg.max_examples)
    out = Path(output_dir) / mode
    out.mkdir(parents=True, exist_ok=True)
    predictions = []
    graph = build_graph(model, effective_cfg) if mode in GRAPH_MODES else None
    for ex in _progress(examples, desc=mode, unit="problem", leave=True):
        started = time.perf_counter()
        try:
            if mode == "bare":
                result = run_bare(model, ex.problem)
                state = _baseline_state(ex, result, mode, cfg, started)
            elif mode == "strong_prompt":
                result = run_strong_prompt(model, ex.problem)
                state = _baseline_state(ex, result, mode, cfg, started)
            elif mode == "python_tool":
                result = run_python_tool_baseline(model, ex.problem)
                state = _baseline_state(ex, result, mode, cfg, started)
            elif mode in GRAPH_MODES:
                initial = make_initial_state(
                    run_id=str(uuid4()),
                    problem_id=ex.id,
                    problem=ex.problem,
                    target_answer=None,
                    subject=ex.subject,
                    difficulty=ex.difficulty,
                    mode=mode,
                    model_name=effective_cfg.model_name,
                    temperature=effective_cfg.temperature,
                    seed=effective_cfg.random_seed,
                    max_llm_calls=effective_cfg.max_llm_calls_per_problem,
                    max_planner_calls=effective_cfg.max_planner_calls_per_problem,
                    max_solver_calls=effective_cfg.max_solver_calls_per_problem,
                    max_critic_calls=effective_cfg.max_critic_calls_per_problem,
                    max_repair_attempts=effective_cfg.max_repair_attempts_per_problem,
                    max_tool_calls=effective_cfg.max_tool_calls_per_problem,
                    conservative_candidate_selection=effective_cfg.conservative_candidate_selection,
                    enable_strategy_protocols=effective_cfg.enable_strategy_protocols,
                    enable_adaptive_strategy=effective_cfg.enable_adaptive_strategy,
                    enable_pattern_discovery=effective_cfg.enable_pattern_discovery,
                )
                recursion_limit = max(40, effective_cfg.max_llm_calls_per_problem * 8 + 24)
                state = graph.invoke(initial, config={"recursion_limit": recursion_limit})
                state["target_answer"] = ex.target
                state["latency_sec"] = time.perf_counter() - started
            else:
                raise ValueError(mode)
        except Exception as exc:
            state = _error_state(ex, mode, cfg, started, exc)
        prediction = _prediction_from_state(state)
        state["solved_by"] = prediction.get("solved_by")
        state["is_correct"] = prediction.get("is_correct")
        state["is_verified"] = prediction.get("is_verified")
        state["oracle_is_verified"] = prediction.get("oracle_is_verified")
        state["runtime_is_verified"] = prediction.get("runtime_is_verified")
        state["verifier_results"] = prediction.get("verifier_results")
        state["runtime_verifier_results"] = prediction.get("runtime_verifier_results")
        state["oracle_verifier_results"] = prediction.get("oracle_verifier_results")
        state["candidate_selection"] = prediction.get("candidate_selection")
        predictions.append(prediction)
        append_jsonl(out / "predictions.jsonl", [prediction])
        append_jsonl(out / "traces.jsonl", [{"problem_id": ex.id, "trace_events": state.get("trace_events", [])}])
        write_problem_report(output_dir, mode, state)
    metrics = aggregate_metrics(predictions)
    write_json(out / "metrics.json", metrics)
    summary = out / "summary.md"
    summary.write_text(f"# {mode}\n\n```json\n{json.dumps(metrics, indent=2)}\n```\n", encoding="utf-8")
    return metrics


def run_ablation(model, cfg: HarnessConfig, modes: list[str] | None = None, output_dir: str | Path | None = None) -> dict:
    selected = modes or CORE_MODES
    out = Path(output_dir or cfg.output_dir)
    if selected and all(mode in DATA_MODES for mode in selected):
        return run_data_ablation(model, cfg, selected, out)
    combined = {}
    for mode in _progress(selected, desc="ablation modes", unit="mode", leave=True):
        combined[mode] = run_mode(mode, model, cfg, out)
    write_run_report(out, combined, cfg.model_name, cfg.max_examples)
    return combined


def _progress(iterable, **kwargs):
    if tqdm is None:
        return iterable
    return tqdm(iterable, dynamic_ncols=True, **kwargs)


def _cfg_for_mode(mode: str, cfg: HarnessConfig) -> HarnessConfig:
    if mode == "full_no_tools":
        return replace(cfg, enable_deterministic_tools=False, max_tool_calls_per_problem=0)
    if mode == "full_tools_no_repair":
        return replace(cfg, enable_deterministic_tools=True, max_repair_attempts_per_problem=0, max_critic_calls_per_problem=0)
    if mode == "full_tools_direct_repair":
        return replace(cfg, enable_deterministic_tools=True, max_repair_attempts_per_problem=1, max_critic_calls_per_problem=0)
    if mode == "full_tools_repair_critic":
        return replace(cfg, enable_deterministic_tools=True, max_repair_attempts_per_problem=1, max_critic_calls_per_problem=1, enable_semantic_cache=False)
    if mode == "full_all":
        return replace(cfg, enable_deterministic_tools=True, max_repair_attempts_per_problem=max(1, cfg.max_repair_attempts_per_problem))
    if mode == "strategy_paradigms_only":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="relevant",
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "strategy_techniques_only":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["olympiad_techniques"],
            strategy_control="relevant",
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "strategy_paradigms_minimal":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="relevant",
            strategy_selection_profile="strict",
            strategy_context_style="minimal",
            max_strategy_cards=1,
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "strategy_paradigms_names_only":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="relevant",
            strategy_selection_profile="strict",
            strategy_context_style="names_only",
            max_strategy_cards=1,
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "strategy_all_no_tools":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms", "olympiad_techniques"],
            strategy_control="relevant",
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "strategy_all_with_tools":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms", "olympiad_techniques"],
            strategy_control="relevant",
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "strategy_all_with_repair":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms", "olympiad_techniques"],
            strategy_control="relevant",
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=1,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "random_strategy_cards":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms", "olympiad_techniques"],
            strategy_control="random",
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "wrong_domain_strategy_cards":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms", "olympiad_techniques"],
            strategy_control="wrong_domain",
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "strategy_protocols_only":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms", "olympiad_techniques"],
            strategy_control="relevant",
            enable_strategy_protocols=True,
            max_strategy_protocols=1,
            strategy_protocol_control="relevant",
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "strategy_protocols_with_tools":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms", "olympiad_techniques"],
            strategy_control="relevant",
            enable_strategy_protocols=True,
            max_strategy_protocols=1,
            strategy_protocol_control="relevant",
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "random_strategy_protocols":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms", "olympiad_techniques"],
            strategy_control="random",
            enable_strategy_protocols=True,
            max_strategy_protocols=1,
            strategy_protocol_control="random",
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "wrong_domain_strategy_protocols":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms", "olympiad_techniques"],
            strategy_control="wrong_domain",
            enable_strategy_protocols=True,
            max_strategy_protocols=1,
            strategy_protocol_control="wrong_domain",
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "strategy_protocols_with_conservative_repair":
        return replace(
            cfg,
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms", "olympiad_techniques"],
            strategy_control="relevant",
            enable_strategy_protocols=True,
            max_strategy_protocols=1,
            strategy_protocol_control="relevant",
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=1,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "adaptive_tools_or_strategy":
        return replace(
            cfg,
            enable_adaptive_strategy=True,
            adaptive_strategy_control="relevant",
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="relevant",
            max_strategy_cards=2,
            enable_strategy_protocols=False,
            max_strategy_protocols=0,
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "adaptive_strategy_no_tools":
        return replace(
            cfg,
            enable_adaptive_strategy=True,
            adaptive_strategy_control="relevant",
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="relevant",
            max_strategy_cards=2,
            enable_strategy_protocols=False,
            max_strategy_protocols=0,
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "adaptive_random_strategy":
        return replace(
            cfg,
            enable_adaptive_strategy=True,
            adaptive_strategy_control="random",
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="random",
            max_strategy_cards=2,
            enable_strategy_protocols=False,
            max_strategy_protocols=0,
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "adaptive_wrong_domain_strategy":
        return replace(
            cfg,
            enable_adaptive_strategy=True,
            adaptive_strategy_control="wrong_domain",
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="wrong_domain",
            max_strategy_cards=2,
            enable_strategy_protocols=False,
            max_strategy_protocols=0,
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "adaptive_tools_or_minimal_strategy":
        return replace(
            cfg,
            enable_adaptive_strategy=True,
            adaptive_strategy_control="relevant",
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="relevant",
            strategy_selection_profile="strict",
            strategy_context_style="minimal",
            max_strategy_cards=1,
            enable_strategy_protocols=False,
            max_strategy_protocols=0,
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "adaptive_random_minimal_strategy":
        return replace(
            cfg,
            enable_adaptive_strategy=True,
            adaptive_strategy_control="random",
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="random",
            strategy_selection_profile="strict",
            strategy_context_style="minimal",
            max_strategy_cards=1,
            enable_strategy_protocols=False,
            max_strategy_protocols=0,
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "adaptive_wrong_domain_minimal_strategy":
        return replace(
            cfg,
            enable_adaptive_strategy=True,
            adaptive_strategy_control="wrong_domain",
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="wrong_domain",
            strategy_selection_profile="strict",
            strategy_context_style="minimal",
            max_strategy_cards=1,
            enable_strategy_protocols=False,
            max_strategy_protocols=0,
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "adaptive_tools_or_strategy_names_only":
        return replace(
            cfg,
            enable_adaptive_strategy=True,
            adaptive_strategy_control="relevant",
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="relevant",
            strategy_selection_profile="strict",
            strategy_context_style="names_only",
            max_strategy_cards=1,
            enable_strategy_protocols=False,
            max_strategy_protocols=0,
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "pattern_runtime_only":
        return replace(
            cfg,
            enable_pattern_discovery=True,
            max_pattern_tools=3,
            pattern_control="relevant",
            enable_strategy_retrieval=False,
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "adaptive_tools_or_pattern":
        return replace(
            cfg,
            enable_adaptive_strategy=True,
            adaptive_strategy_control="relevant",
            enable_pattern_discovery=True,
            max_pattern_tools=3,
            pattern_control="relevant",
            enable_strategy_retrieval=False,
            enable_strategy_protocols=False,
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "adaptive_tools_or_strategy_or_pattern":
        return replace(
            cfg,
            enable_adaptive_strategy=True,
            adaptive_strategy_control="relevant",
            enable_pattern_discovery=True,
            max_pattern_tools=3,
            pattern_control="relevant",
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="relevant",
            strategy_selection_profile="strict",
            strategy_context_style="minimal",
            max_strategy_cards=1,
            enable_strategy_protocols=False,
            max_strategy_protocols=0,
            enable_deterministic_tools=True,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "strategy_plus_pattern_no_tools":
        return replace(
            cfg,
            enable_pattern_discovery=True,
            max_pattern_tools=3,
            pattern_control="relevant",
            enable_strategy_retrieval=True,
            strategy_banks=["research_paradigms"],
            strategy_control="relevant",
            strategy_selection_profile="strict",
            strategy_context_style="minimal",
            max_strategy_cards=1,
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    if mode == "random_pattern_control":
        return replace(
            cfg,
            enable_pattern_discovery=True,
            max_pattern_tools=1,
            pattern_control="random",
            enable_strategy_retrieval=False,
            enable_deterministic_tools=False,
            max_tool_calls_per_problem=0,
            max_repair_attempts_per_problem=0,
            max_critic_calls_per_problem=0,
            conservative_candidate_selection=True,
        )
    return cfg


def _baseline_state(ex, result: dict, mode: str, cfg: HarnessConfig, started: float) -> dict:
    scoring = score_prediction(result.get("final_answer"), ex.target)
    classification = classify_problem(ex.problem)
    obligations = build_obligations(ex.problem, classification)
    tool_plans = plan_math_tools(ex.problem)
    raw_output = result.get("raw_output") or ""
    verifier_text = raw_output or f"Final answer: {result.get('final_answer')}"
    if result.get("final_answer") and extract_answer(raw_output) != result.get("final_answer"):
        verifier_text = f"Final answer: {result.get('final_answer')}"
    verifier_results = verify_candidate(verifier_text, ex.target)
    is_verified = final_gate_passed(verifier_results)
    latency = time.perf_counter() - started
    return {
        "run_id": str(uuid4()),
        "problem_id": ex.id,
        "problem": ex.problem,
        "target_answer": ex.target,
        "mode": mode,
        "model_name": cfg.model_name,
        "raw_output": raw_output,
        "candidate_answers": [{"text": raw_output, "answer": result.get("final_answer")}],
        "final_answer": result.get("final_answer"),
        "is_correct": scoring["is_correct"],
        "is_verified": is_verified,
        "verifier_results": verifier_results,
        "problem_classification": classification,
        "verification_obligations": obligations,
        "tool_applicable": bool(tool_plans),
        "strategy_applicable": _strategy_applicable(classification, bool(tool_plans)),
        "strategy_orchestration_plan": {},
        "selected_strategy_cards": [],
        "selected_strategy_ids": [],
        "strategy_context": None,
        "strategy_events": [],
        "adaptive_route": {},
        "enable_adaptive_strategy": False,
        "selected_protocol_ids": [],
        "protocol_executions": [],
        "protocol_artifacts": [],
        "protocol_context": None,
        "protocol_events": [],
        "protocol_applicable": False,
        "enable_strategy_protocols": False,
        "pattern_artifacts": [],
        "failure_signatures": [],
        "evidence_reports": [],
        "pattern_events": [],
        "enable_pattern_discovery": False,
        "pattern_applicable": False,
        "pattern_route": {},
        "selected_pattern_artifact_ids": [],
        "pattern_context": None,
        "verifier_blocked": bool(verifier_results) and not is_verified,
        "finalization_reason": "verified" if is_verified else "posthoc_unverified",
        "trace_events": result.get("trace_events", []),
        "llm_calls": [{"node": mode}] * result.get("llm_calls", 0),
        "tool_calls": result.get("tool_call_records", [{}] * result.get("tool_calls", 0)),
        "metrics": {
            "solver_attempt_count": 1,
            "planner_call_count": 0,
            "critic_call_count": 0,
            "verifier_failure_count": sum(1 for r in verifier_results if r.get("status") == "failed"),
            "repair_attempted": False,
        },
        "latency_sec": latency,
    }


def _error_state(ex, mode: str, cfg: HarnessConfig, started: float, exc: Exception) -> dict:
    return {
        "run_id": str(uuid4()),
        "problem_id": ex.id,
        "problem": ex.problem,
        "target_answer": ex.target,
        "mode": mode,
        "model_name": cfg.model_name,
        "final_answer": None,
        "is_correct": False,
        "is_verified": False,
        "trace_events": [{"node_id": "error", "details": {"type": type(exc).__name__, "message": str(exc)}}],
        "llm_calls": [],
        "tool_calls": [],
        "verifier_results": [],
        "raw_output": "",
        "candidate_answers": [],
        "pattern_artifacts": [],
        "failure_signatures": [],
        "evidence_reports": [],
        "pattern_events": [],
        "pattern_route": {},
        "selected_pattern_artifact_ids": [],
        "pattern_context": None,
        "finalization_reason": "error",
        "verifier_blocked": False,
        "metrics": {"errors": 1},
        "errors": [{"type": type(exc).__name__, "message": str(exc)}],
        "latency_sec": time.perf_counter() - started,
    }


def _prediction_from_state(state: dict) -> dict:
    raw_runtime_verifier_results = state.get("verifier_results", [])
    has_graph_runtime_verifier = any(r.get("verifier_type") == "runtime_non_oracle_gate" for r in raw_runtime_verifier_results)
    runtime_verifier_results = raw_runtime_verifier_results if has_graph_runtime_verifier else []
    runtime_verifier_failures = sum(1 for r in runtime_verifier_results if r.get("status") == "failed")
    candidates = state.get("candidate_answers") or []
    selection = state.get("candidate_selection") or {}
    selected_candidate = _selected_candidate(state)
    classification = state.get("problem_classification") or {}
    selected_checker = selected_candidate.get("checker_results") or {}
    strategy_summary = _strategy_prediction_summary(state)
    protocol_summary = _protocol_prediction_summary(state, selected_candidate)
    adaptive_summary = _adaptive_prediction_summary(state, selected_candidate)
    pattern_summary = _pattern_prediction_summary(state, selected_candidate)
    selected_obligations = selected_checker.get("obligations") or state.get("verification_obligations", [])
    obligation_counts = selected_checker.get("obligation_status_counts") or _obligation_status_counts(selected_obligations)
    obligation_rate = selected_checker.get("obligation_pass_rate")
    if obligation_rate is None:
        obligation_rate = _obligation_pass_rate(selected_obligations)
    raw_output = state.get("raw_output") or str(selected_candidate.get("text") or "") or _latest_raw_output(state)
    extracted = extract_answer(raw_output) or state.get("final_answer")
    scoring = score_prediction(state.get("final_answer"), state.get("target_answer"))
    oracle_text = raw_output or f"Final answer: {state.get('final_answer')}"
    if state.get("final_answer") and extract_answer(oracle_text) != state.get("final_answer"):
        oracle_text = f"Final answer: {state.get('final_answer')}"
    oracle_verifier_results = verify_candidate(oracle_text, state.get("target_answer"))
    oracle_is_verified = final_gate_passed(oracle_verifier_results)
    oracle_verifier_failures = sum(1 for r in oracle_verifier_results if r.get("status") == "failed")
    status_by_type = {r.get("verifier_type"): r.get("status") for r in oracle_verifier_results}
    runtime_status_by_type = {r.get("verifier_type"): r.get("status") for r in runtime_verifier_results}
    metrics = state.get("metrics", {})
    is_correct = bool(scoring["is_correct"])
    solved_by = _solved_by(state, is_correct, oracle_is_verified)
    first_answer = candidates[0].get("answer") if candidates else None
    latest_answer = candidates[-1].get("answer") if candidates else None
    first_norm = normalize_answer(first_answer)
    latest_norm = normalize_answer(latest_answer)
    selected_norm = normalize_answer(selection.get("selected_answer") or state.get("final_answer"))
    repair_changed_answer = bool(len(candidates) > 1 and first_norm and latest_norm and first_norm != latest_norm)
    repair_overwrote_first = bool(repair_changed_answer and selected_norm == latest_norm and selected_norm != first_norm)
    selected_score = next((row for row in selection.get("candidate_scores", []) if row.get("candidate_id") == selection.get("selected_candidate_id")), {})
    unsupported_repair_overwrite = bool(repair_overwrote_first and "unsupported_changed_answer" in selected_score.get("flags", []))
    return {
        "run_id": state.get("run_id"),
        "problem_id": state.get("problem_id"),
        "mode": state.get("mode"),
        "raw_model_output": raw_output,
        "extracted_answer": extracted,
        "final_answer": state.get("final_answer"),
        "target_answer": state.get("target_answer"),
        "normalized_prediction": normalize_answer(state.get("final_answer")),
        "normalized_target": normalize_answer(state.get("target_answer")),
        "scoring": scoring,
        "is_correct": is_correct,
        "is_verified": oracle_is_verified,
        "oracle_is_verified": oracle_is_verified,
        "runtime_is_verified": bool(state.get("is_verified")) if has_graph_runtime_verifier else None,
        "verifier_statuses": status_by_type,
        "runtime_verifier_statuses": runtime_status_by_type,
        "verifier_results": oracle_verifier_results,
        "oracle_verifier_results": oracle_verifier_results,
        "runtime_verifier_results": runtime_verifier_results,
        "candidate_answers": candidates,
        "candidate_count": len(candidates),
        "selected_candidate_id": selection.get("selected_candidate_id") or state.get("selected_candidate_id"),
        "selected_answer": selection.get("selected_answer") or state.get("final_answer"),
        "selection_basis": selection.get("selection_basis"),
        "selection_confidence": selection.get("selection_confidence"),
        "selection_reason": selection.get("selection_reason"),
        "candidate_scores": selection.get("candidate_scores", []),
        "candidate_selection": selection,
        "problem_domain": classification.get("domain"),
        "problem_types": classification.get("problem_types", []),
        "answer_type": classification.get("answer_type"),
        "tool_applicable": bool(state.get("tool_applicable")),
        "tool_plan_status": state.get("metrics", {}).get("tool_plan_status"),
        "strategy_applicable": bool(state.get("strategy_applicable")),
        **strategy_summary,
        **protocol_summary,
        **adaptive_summary,
        **pattern_summary,
        "verification_obligations": selected_obligations,
        "obligation_status_counts": obligation_counts,
        "obligation_pass_rate": obligation_rate,
        "candidate_evidence_scores": [
            {
                "candidate_id": candidate.get("candidate_id"),
                "answer": candidate.get("answer"),
                "source": candidate.get("source"),
                "evidence_score": candidate.get("evidence_score", 0.0),
                "checker_status": candidate.get("checker_status"),
                "runtime_verified_by": candidate.get("runtime_verified_by", []),
                "protocol_support_score": candidate.get("protocol_support_score", 0.0),
            }
            for candidate in candidates
        ],
        "selected_evidence_score": selection.get("selected_evidence_score", selected_candidate.get("evidence_score", 0.0)),
        "selected_runtime_verified_by": selection.get("selected_runtime_verified_by", selected_candidate.get("runtime_verified_by", [])),
        "checker_status": selected_candidate.get("checker_status"),
        "checker_failure_reasons": selected_checker.get("failure_reasons", selected_candidate.get("failed_obligations", [])),
        "portfolio_attempted": bool(state.get("portfolio_attempted", False)),
        "portfolio_candidate_count": int(state.get("portfolio_candidate_count", 0) or 0),
        "repair_changed_answer": repair_changed_answer,
        "repair_overwrote_first_answer": repair_overwrote_first,
        "unsupported_repair_overwrite": unsupported_repair_overwrite,
        "first_answer": first_answer,
        "latest_answer": latest_answer,
        "format_pass": status_by_type.get("format") == "passed",
        "numeric_or_symbolic_pass": status_by_type.get("numeric_or_symbolic") == "passed",
        "final_answer_gate_pass": status_by_type.get("final_answer_gate") == "passed",
        "llm_calls": len(state.get("llm_calls", [])),
        "tool_calls": len(state.get("tool_calls", [])),
        "planner_call_count": metrics.get("planner_call_count", 0),
        "solver_attempt_count": metrics.get("solver_attempt_count", 0),
        "critic_call_count": metrics.get("critic_call_count", 0),
        "latency_sec": state.get("latency_sec", 0.0),
        "duplicate_attempts": metrics.get("duplicate_attempts", 0),
        "cache_hits": metrics.get("cache_hits", 0),
        "cache_events": len(state.get("cache_events", [])),
        "verifier_failures": oracle_verifier_failures,
        "runtime_verifier_failures": runtime_verifier_failures,
        "repairs": metrics.get("repairs", 0),
        "repair_attempted": bool(metrics.get("repair_attempted", False)),
        "repair_success": is_correct and oracle_is_verified and metrics.get("repairs", 0) > 0,
        "repair_source": metrics.get("repair_source"),
        "repair_request": state.get("repair_request"),
        "solved_by": solved_by,
        "mechanism_flags": {
            "first_pass_llm": solved_by == "first_pass_llm",
            "deterministic_tool": solved_by == "deterministic_tool",
            "direct_repair": solved_by == "direct_repair",
            "tool_guided_repair": solved_by == "tool_guided_repair",
            "format_repair": solved_by == "format_repair",
            "canonicalization": solved_by == "canonicalization",
            "critic_repair": solved_by == "critic_repair",
            "correct_unverified": solved_by == "correct_unverified",
        },
        "finalization_reason": state.get("finalization_reason"),
        "verifier_blocked": bool(state.get("verifier_blocked")),
        "failure_reason": _failure_reason(state, oracle_verifier_failures, is_correct, oracle_is_verified),
    }


def _latest_raw_output(state: dict) -> str:
    candidates = state.get("candidate_answers") or []
    if candidates:
        return str(candidates[-1].get("text") or "")
    llm_calls = state.get("llm_calls") or []
    if llm_calls:
        return str(llm_calls[-1].get("response") or "")
    return ""


def _selected_candidate(state: dict) -> dict:
    candidates = state.get("candidate_answers") or []
    selected_id = (state.get("candidate_selection") or {}).get("selected_candidate_id") or state.get("selected_candidate_id")
    if selected_id:
        for candidate in candidates:
            if candidate.get("candidate_id") == selected_id:
                return candidate
    if candidates:
        return candidates[-1]
    return {}


def _failure_reason(state: dict, verifier_failures: int, is_correct: bool | None = None, is_verified: bool | None = None) -> str | None:
    correct = bool(state.get("is_correct")) if is_correct is None else bool(is_correct)
    verified = bool(state.get("is_verified")) if is_verified is None else bool(is_verified)
    if correct and verified:
        return None
    if state.get("errors"):
        return "exception"
    if not state.get("final_answer"):
        return state.get("finalization_reason") or "missing_final_answer"
    if verifier_failures:
        return state.get("finalization_reason") or "verifier_failed"
    if not correct:
        return "scorer_mismatch"
    return None


def _solved_by(state: dict, is_correct: bool | None = None, is_verified: bool | None = None) -> str:
    correct = bool(state.get("is_correct")) if is_correct is None else bool(is_correct)
    verified = bool(state.get("is_verified")) if is_verified is None else bool(is_verified)
    if not correct:
        return "unsolved"
    if not verified:
        return "correct_unverified"
    metrics = state.get("metrics", {})
    selected = _selected_candidate(state)
    if metrics.get("repairs", 0) > 0:
        if selected.get("source") == "deterministic_tool":
            return "deterministic_tool"
        if selected.get("source") == "first_pass_llm":
            return "first_pass_llm"
        if int(metrics.get("critic_call_count", 0)) > 0 or selected.get("source") == "critic_repair_llm":
            return "critic_repair"
        source = metrics.get("repair_source")
        if source == "tool_guided":
            return "tool_guided_repair"
        if source == "format_only":
            return "format_repair"
        if source == "canonicalization":
            return "canonicalization"
        return "direct_repair"
    if selected.get("source_tool_call_id") or selected.get("source") == "deterministic_tool" or state.get("tool_calls"):
        return "deterministic_tool"
    return "first_pass_llm"


def _obligation_status_counts(obligations: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for obligation in obligations or []:
        status = str(obligation.get("status") or "unknown")
        counts[status] = counts.get(status, 0) + 1
    return counts


def _obligation_pass_rate(obligations: list[dict]) -> float | None:
    checked = [o for o in obligations or [] if o.get("status") in {"passed", "failed"}]
    if not checked:
        return None
    return sum(1 for o in checked if o.get("status") == "passed") / len(checked)


def _strategy_applicable(classification: dict, tool_applicable: bool) -> bool:
    domain = classification.get("domain")
    problem_types = set(classification.get("problem_types") or [])
    return bool(domain and domain != "unknown" and (not tool_applicable or problem_types - {"arithmetic"}))


def _strategy_prediction_summary(state: dict) -> dict:
    cards = state.get("selected_strategy_cards") or []
    plan = state.get("strategy_orchestration_plan") or {}
    ids = [card.get("strategy_id") for card in cards]
    banks = [card.get("bank") for card in cards]
    domains = [card.get("domain") for card in cards]
    return {
        "selected_strategy_ids": ids,
        "selected_strategy_count": len(cards),
        "selected_research_paradigm_count": sum(1 for bank in banks if bank == "research_paradigms"),
        "selected_olympiad_technique_count": sum(1 for bank in banks if bank == "olympiad_techniques"),
        "selected_strategy_domains": sorted(set(d for d in domains if d)),
        "strategy_context_chars": len(state.get("strategy_context") or ""),
        "strategy_selection_reason": plan.get("reason"),
        "strategy_control": plan.get("control"),
        "strategy_selection_profile": plan.get("selection_profile"),
        "strategy_context_style": plan.get("context_style"),
        "strategy_orchestration_plan": plan,
        "selected_strategy_cards": cards,
    }


def _protocol_prediction_summary(state: dict, selected_candidate: dict) -> dict:
    executions = state.get("protocol_executions") or []
    artifacts = state.get("protocol_artifacts") or []
    failures = [e for e in executions if e.get("status") == "failed"]
    successes = [e for e in executions if e.get("status") == "completed"]
    artifact_types = [a.get("artifact_type") for a in artifacts]
    return {
        "selected_protocol_ids": state.get("selected_protocol_ids") or [],
        "protocol_execution_count": len(executions),
        "protocol_success_count": len(successes),
        "protocol_failure_count": len(failures),
        "protocol_artifact_count": len(artifacts),
        "protocol_artifact_types": sorted(set(t for t in artifact_types if t)),
        "used_protocol_ids": selected_candidate.get("used_protocol_ids", []),
        "protocol_support_score": selected_candidate.get("protocol_support_score", 0.0),
        "protocol_support_summary": selected_candidate.get("protocol_support_summary"),
        "protocol_applicable": bool(state.get("protocol_applicable")),
        "protocol_context_chars": len(state.get("protocol_context") or ""),
        "protocol_executions": executions,
        "protocol_artifacts": artifacts,
    }


def _pattern_prediction_summary(state: dict, selected_candidate: dict) -> dict:
    artifacts = state.get("pattern_artifacts") or []
    useful = [a for a in artifacts if a.get("kind") != "PatternFailure"]
    kinds = [a.get("kind") for a in artifacts]
    route = state.get("pattern_route") or {}
    selected_ids = selected_candidate.get("supporting_artifact_ids") or state.get("selected_pattern_artifact_ids") or []
    return {
        "pattern_applicable": bool(state.get("pattern_applicable")),
        "pattern_need": route.get("pattern_need", 0.0),
        "pattern_types": route.get("pattern_types", []),
        "pattern_artifact_count": len(artifacts),
        "pattern_useful_artifact_count": len(useful),
        "pattern_artifact_kinds": sorted(set(k for k in kinds if k)),
        "selected_pattern_artifact_ids": selected_ids,
        "pattern_context_chars": len(state.get("pattern_context") or ""),
        "pattern_events": state.get("pattern_events", []),
        "pattern_route": route,
        "evidence_tier": selected_candidate.get("evidence_tier"),
        "evidence_score": selected_candidate.get("evidence_score", 0.0),
        "supporting_artifact_ids": selected_candidate.get("supporting_artifact_ids", []),
        "contradicting_artifact_ids": selected_candidate.get("contradicting_artifact_ids", []),
        "open_obligations": selected_candidate.get("open_obligations", []),
        "pattern_artifacts": artifacts,
        "evidence_reports": state.get("evidence_reports", []),
        "failure_signatures": state.get("failure_signatures", []),
    }


def _adaptive_prediction_summary(state: dict, selected_candidate: dict) -> dict:
    route = state.get("adaptive_route") or {}
    metrics = state.get("metrics") or {}
    strategy_count = len(state.get("selected_strategy_cards") or [])
    tool_verified_before_strategy = bool(route.get("route") == "tool_first" and not strategy_count)
    strategy_used_after_tool_failure = bool(route.get("route") in {"strategy_first", "tool_then_strategy", "strategy_only"} and strategy_count)
    source = selected_candidate.get("source") or "none"
    return {
        "adaptive_route": route.get("route"),
        "adaptive_route_reason": route.get("reason"),
        "tool_confidence": route.get("tool_confidence"),
        "strategy_confidence": route.get("strategy_confidence"),
        "strategy_injected": bool(strategy_count),
        "tool_verified_before_strategy": tool_verified_before_strategy,
        "strategy_used_after_tool_failure": strategy_used_after_tool_failure,
        "adaptive_selected_source": source,
        "adaptive_route_details": route,
        "adaptive_tool_plan_status": metrics.get("tool_plan_status"),
    }
