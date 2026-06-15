from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

from langgraph_math_research_agent.config import HarnessConfig
from langgraph_math_research_agent.data_analysis.artifacts import build_artifact_context, build_dataset_artifacts
from langgraph_math_research_agent.data_analysis.code_runner import extract_answer_from_output, extract_python_code, run_python_code
from langgraph_math_research_agent.data_analysis.datasets import DataAnalysisExample, load_data_analysis_dataset
from langgraph_math_research_agent.data_analysis.metrics import aggregate_data_metrics
from langgraph_math_research_agent.data_analysis.reports import write_data_problem_report, write_data_run_report
from langgraph_math_research_agent.data_analysis.skills import data_skill_context
from langgraph_math_research_agent.evaluation.scorers import score_prediction
from langgraph_math_research_agent.tracing.trace_writer import append_jsonl, write_json
from langgraph_math_research_agent.verification.answer_extractor import normalize_answer


DATA_MODES = ["data_strong_prompt", "data_python_tool", "data_research_runtime"]


def run_data_mode(mode: str, model, cfg: HarnessConfig, output_dir: str | Path) -> dict:
    examples = load_data_analysis_dataset(cfg.dataset_path, cfg.max_examples)
    out = Path(output_dir) / mode
    out.mkdir(parents=True, exist_ok=True)
    predictions = []
    for ex in examples:
        state = run_data_example(mode, model, cfg, ex)
        prediction = prediction_from_data_state(state)
        predictions.append(prediction)
        append_jsonl(out / "predictions.jsonl", [prediction])
        append_jsonl(out / "traces.jsonl", [{"problem_id": ex.id, "trace_events": state.get("trace_events", [])}])
        write_data_problem_report(output_dir, mode, state)
    metrics = aggregate_data_metrics(predictions)
    write_json(out / "metrics.json", metrics)
    (out / "summary.md").write_text(f"# {mode}\n\n```json\n{json.dumps(metrics, indent=2)}\n```\n", encoding="utf-8")
    return metrics


def run_data_ablation(model, cfg: HarnessConfig, modes: list[str], output_dir: str | Path) -> dict:
    combined = {mode: run_data_mode(mode, model, cfg, output_dir) for mode in modes}
    write_data_run_report(output_dir, combined, cfg.model_name, cfg.max_examples)
    return combined


def run_data_example(mode: str, model, cfg: HarnessConfig, ex: DataAnalysisExample) -> dict[str, Any]:
    started = time.perf_counter()
    artifacts = build_dataset_artifacts(ex.data_files)
    artifact_context = build_artifact_context(artifacts)
    trace_events = [
        {"node_id": "data_intake", "details": {"data_files": [str(path) for path in ex.data_files]}},
        {"node_id": "data_artifact_builder", "details": {"artifact_count": len(artifacts)}},
    ]
    llm_calls = 0
    tool_calls = []
    raw_output = ""
    final_answer = None
    analysis_code = None
    execution = {"status": "not_run", "answer": None}

    if mode == "data_strong_prompt":
        prompt = _strong_prompt(ex, artifact_context)
        raw_output = model.invoke(prompt).content
        llm_calls += 1
        final_answer = _extract_data_answer(raw_output)
        trace_events.append({"node_id": "data_strong_prompt", "details": {"answer": final_answer}})
    elif mode in {"data_python_tool", "data_research_runtime"}:
        prompt = _code_prompt(ex, artifact_context, mode == "data_research_runtime")
        raw_output = model.invoke(prompt).content
        llm_calls += 1
        analysis_code = _extract_code_from_json(raw_output) or extract_python_code(raw_output)
        if analysis_code:
            execution = run_python_code(analysis_code, timeout_sec=min(20, cfg.max_runtime_sec_per_problem), cwd=_common_cwd(ex.data_files))
            tool_calls.append({"tool": "python", "status": execution.get("status"), "stdout": execution.get("stdout"), "stderr": execution.get("stderr")})
            final_answer = execution.get("answer") or _extract_data_answer(raw_output)
        else:
            execution = {"status": "no_code", "answer": None, "stdout": "", "stderr": ""}
            final_answer = _extract_data_answer(raw_output)
        trace_events.append({"node_id": "data_code_executor", "details": {"status": execution.get("status"), "answer": final_answer}})
    else:
        raise ValueError(mode)

    scoring = score_prediction(final_answer, ex.target)
    evidence_supported = execution.get("status") == "passed" and final_answer is not None
    evidence_report = {
        "candidate_id": "data_candidate_1",
        "tier": "finite_support" if evidence_supported else "unverified",
        "evidence_score": 0.7 if evidence_supported else 0.0,
        "passed_checks": ["python_execution"] if evidence_supported else [],
        "failed_checks": [] if evidence_supported else ["python_execution"],
        "summary": "Answer came from executed analysis code." if evidence_supported else "No executed-code evidence.",
    }
    return {
        "run_id": str(uuid4()),
        "problem_id": ex.id,
        "question": ex.question,
        "problem": ex.question,
        "target_answer": ex.target,
        "mode": mode,
        "model_name": cfg.model_name,
        "data_files": [str(path) for path in ex.data_files],
        "data_artifacts": artifacts,
        "data_artifact_context": artifact_context,
        "analysis_code": analysis_code,
        "execution_result": execution,
        "raw_output": raw_output,
        "final_answer": final_answer,
        "normalized_prediction": normalize_answer(final_answer),
        "normalized_target": normalize_answer(ex.target),
        "is_correct": bool(scoring["is_correct"]),
        "is_verified": evidence_supported,
        "scoring": scoring,
        "evidence_reports": [evidence_report],
        "trace_events": trace_events,
        "llm_calls": llm_calls,
        "tool_calls": tool_calls,
        "latency_sec": time.perf_counter() - started,
    }


def prediction_from_data_state(state: dict[str, Any]) -> dict[str, Any]:
    scoring = state.get("scoring") or score_prediction(state.get("final_answer"), state.get("target_answer"))
    execution = state.get("execution_result") or {}
    return {
        "run_id": state.get("run_id"),
        "problem_id": state.get("problem_id"),
        "mode": state.get("mode"),
        "question": state.get("question"),
        "data_files": state.get("data_files", []),
        "raw_model_output": state.get("raw_output"),
        "analysis_code": state.get("analysis_code"),
        "execution_result": execution,
        "final_answer": state.get("final_answer"),
        "target_answer": state.get("target_answer"),
        "normalized_prediction": state.get("normalized_prediction"),
        "normalized_target": state.get("normalized_target"),
        "scoring": scoring,
        "is_correct": bool(scoring.get("is_correct")),
        "is_verified": bool(state.get("is_verified")),
        "format_pass": state.get("final_answer") not in {None, ""},
        "code_execution_status": execution.get("status"),
        "code_execution_passed": execution.get("status") == "passed",
        "data_artifact_count": len(state.get("data_artifacts", [])),
        "data_artifact_types": [artifact.get("artifact_type") for artifact in state.get("data_artifacts", [])],
        "evidence_supported": any(report.get("tier") != "unverified" for report in state.get("evidence_reports", [])),
        "evidence_reports": state.get("evidence_reports", []),
        "llm_calls": state.get("llm_calls", 0),
        "tool_calls": len(state.get("tool_calls", [])),
        "latency_sec": state.get("latency_sec", 0.0),
    }


def _strong_prompt(ex: DataAnalysisExample, artifact_context: str) -> str:
    return f"""You are a data analyst. Answer the question from the provided dataset summary.
Do not show reasoning. Return exactly one line: Final answer: <answer>

Question:
{ex.question}

{artifact_context}
"""


def _code_prompt(ex: DataAnalysisExample, artifact_context: str, include_skills: bool) -> str:
    files = "\n".join(f"- {path.name}: {path}" for path in ex.data_files)
    skills = f"\n{data_skill_context()}\n" if include_skills else ""
    return f"""You are a careful data-analysis agent. Write Python code to answer the question using the CSV files.
Return either strict JSON with key "python_code" or a single Python code block.
The code must print exactly one line: Final answer: <answer>
Use pandas if helpful. Do not fabricate data.

Question:
{ex.question}

CSV files:
{files}

{artifact_context}
{skills}
"""


def _extract_code_from_json(text: str) -> str | None:
    try:
        data = json.loads(text)
        code = data.get("python_code") or data.get("code")
        return str(code).strip() if code else None
    except Exception:
        match = re.search(r"\{.*\}", text, flags=re.S)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
            code = data.get("python_code") or data.get("code")
            return str(code).strip() if code else None
        except Exception:
            return None


def _extract_data_answer(text: str) -> str | None:
    return extract_answer_from_output(text)


def _common_cwd(files: list[Path]) -> Path | None:
    if not files:
        return None
    try:
        return Path(os.path.commonpath([str(path.parent) for path in files]))
    except Exception:
        return files[0].parent
