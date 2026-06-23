from __future__ import annotations

import hashlib
import ast
import json
import os
import re
import shutil
import sqlite3
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd

from langgraph_math_research_agent.config import HarnessConfig
from langgraph_math_research_agent.data_analysis.artifacts import (
    build_analysis_plan,
    build_artifact_context,
    build_code_artifact,
    build_compiler_artifacts,
    build_dataset_artifacts,
    build_evidence_selection_artifact,
    build_hypothesis_ledger_artifact,
    build_hypothesis_record,
    build_result_artifact,
    build_verification_artifact,
)
from langgraph_math_research_agent.data_analysis.code_runner import extract_answer_from_output, extract_python_code, run_python_code
from langgraph_math_research_agent.data_analysis.datasets import DataAnalysisExample, load_data_analysis_dataset
from langgraph_math_research_agent.data_analysis.expert_cards import (
    build_expert_card_context,
    build_expert_cards_artifact,
    retrieve_expert_cards,
)
from langgraph_math_research_agent.data_analysis.grounding_probe import (
    build_grounding_probe,
    build_grounding_probe_context,
)
from langgraph_math_research_agent.data_analysis.metrics import aggregate_data_metrics
from langgraph_math_research_agent.data_analysis.multisupport_audit import (
    build_multisupport_audit_report,
    should_trigger_multisupport_repair,
)
from langgraph_math_research_agent.data_analysis.playbook_engine import (
    build_playbook_context,
    classify_data_task,
    evaluate_playbook_obligations,
    select_playbooks,
)
from langgraph_math_research_agent.data_analysis.query_compiler import (
    compile_query_candidates,
    execute_query_candidate,
    select_compiler_evidence,
)
from langgraph_math_research_agent.data_analysis.reports import write_data_problem_report, write_data_run_report
from langgraph_math_research_agent.data_analysis.scoring import data_answers_equivalent, score_data_prediction
from langgraph_math_research_agent.data_analysis.semantic_checks import (
    build_semantic_risk_report,
    should_run_simple_alternate,
)
from langgraph_math_research_agent.data_analysis.step_planner import build_step_plan, build_step_plan_context
from langgraph_math_research_agent.data_analysis.step_validator import extract_step_outputs, validate_step_outputs
from langgraph_math_research_agent.tracing.trace_writer import append_jsonl, write_json
from langgraph_math_research_agent.verification.answer_extractor import normalize_answer

try:
    from tqdm.auto import tqdm
except Exception:  # pragma: no cover - fallback for minimal installs
    tqdm = None


@dataclass(frozen=True)
class PortfolioVariantConfig:
    variant_id: str
    alternate_self_risk_check: bool = False
    compiler_conflict_margin: bool = False
    boolean_forced_compiler: bool = False
    negation_polarity_check: bool = False
    mean_denominator_guard: bool = False
    sql_dual_verifier: bool = False
    beam_fragile_clean_multisupport: bool = False
    beam_clean_multisupport_diagnostic_only: bool = False
    compiler_veto_simple_alternate: bool = False
    multisupport_audit: bool = False
    multisupport_audit_null_answer: bool = False

    @property
    def enabled_features(self) -> list[str]:
        return [
            name
            for name in (
                "alternate_self_risk_check",
                "compiler_conflict_margin",
                "boolean_forced_compiler",
                "negation_polarity_check",
                "mean_denominator_guard",
                "sql_dual_verifier",
                "beam_fragile_clean_multisupport",
                "beam_clean_multisupport_diagnostic_only",
                "compiler_veto_simple_alternate",
                "multisupport_audit",
                "multisupport_audit_null_answer",
            )
            if getattr(self, name)
        ]

    def to_dict(self) -> dict[str, Any]:
        return {"variant_id": self.variant_id, "enabled_features": self.enabled_features, **asdict(self)}


FAILED_ONLY_REPAIR_DATA_MODES = {"data_research_runtime_failed_only_repair_v1"}
BEAM_REPAIR_DATA_MODES = {"data_research_runtime_beam_repair_v1"}
STEP_TOOLS_DATA_MODES = {"data_research_runtime_step_tools_v1"}
STEP_TOOLS_CONTEXT_MODES = {
    *STEP_TOOLS_DATA_MODES,
    "data_research_runtime_portfolio_v2_beam_v2_step_tools_v1",
}
PORTFOLIO_BEAM_DATA_MODES = {
    "data_research_runtime_portfolio_v2_beam_v1",
    "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1",
    "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1",
    "data_research_runtime_portfolio_v2_beam_v2",
    "data_research_runtime_portfolio_v2_beam_v3",
    "data_research_runtime_portfolio_v2_beam_v4",
    "data_research_runtime_portfolio_v2_beam_v2_step_tools_v1",
}
PORTFOLIO_VARIANT_MODES = {
    "data_research_runtime_portfolio_v2_e1",
    "data_research_runtime_portfolio_v2_e2",
    "data_research_runtime_portfolio_v2_e3",
    "data_research_runtime_portfolio_v2_e4",
    "data_research_runtime_portfolio_v2_e5",
    "data_research_runtime_portfolio_v2_e6",
}
PORTFOLIO_DATA_MODES = {"data_research_runtime_portfolio_v1", "data_research_runtime_portfolio_v2", *PORTFOLIO_VARIANT_MODES}
CONSENSUS_DATA_MODES = {"data_research_runtime_consensus_v1"}
PLAYBOOK_DATA_MODES = {
    "data_research_runtime_playbook_v1",
    "data_research_runtime_random_playbook_v1",
    "data_research_runtime_wrong_domain_playbook_v1",
}
RESEARCH_DATA_MODES = {
    "data_research_runtime",
    *FAILED_ONLY_REPAIR_DATA_MODES,
    *BEAM_REPAIR_DATA_MODES,
    *STEP_TOOLS_DATA_MODES,
    *PLAYBOOK_DATA_MODES,
    "data_research_runtime_expert_cards",
    "data_research_runtime_random_expert_cards",
    "data_research_runtime_wrong_domain_expert_cards",
    "data_research_runtime_compiler",
    *PORTFOLIO_DATA_MODES,
    *PORTFOLIO_BEAM_DATA_MODES,
    *CONSENSUS_DATA_MODES,
}
COMPILER_DATA_MODES = {
    "data_query_compiler_only",
    "data_research_runtime_compiler",
    *PORTFOLIO_DATA_MODES,
    *PORTFOLIO_BEAM_DATA_MODES,
    *BEAM_REPAIR_DATA_MODES,
}
EXPERT_CARD_CONTROLS = {
    "data_research_runtime_expert_cards": "relevant",
    "data_research_runtime_random_expert_cards": "random",
    "data_research_runtime_wrong_domain_expert_cards": "wrong_domain",
}
PLAYBOOK_CONTROLS = {
    "data_research_runtime_playbook_v1": "relevant",
    "data_research_runtime_random_playbook_v1": "random",
    "data_research_runtime_wrong_domain_playbook_v1": "wrong_domain",
}
DATA_MODES = [
    "data_bare",
    "data_raw_with_data",
    "data_strong_prompt",
    "data_python_tool",
    "data_research_runtime",
    "data_research_runtime_failed_only_repair_v1",
    "data_research_runtime_beam_repair_v1",
    "data_research_runtime_step_tools_v1",
    "data_research_runtime_playbook_v1",
    "data_research_runtime_random_playbook_v1",
    "data_research_runtime_wrong_domain_playbook_v1",
    "data_query_compiler_only",
    "data_research_runtime_compiler",
    "data_research_runtime_portfolio_v1",
    "data_research_runtime_portfolio_v2",
    "data_research_runtime_portfolio_v2_beam_v1",
    "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1",
    "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1",
    "data_research_runtime_portfolio_v2_beam_v2",
    "data_research_runtime_portfolio_v2_beam_v3",
    "data_research_runtime_portfolio_v2_beam_v4",
    "data_research_runtime_portfolio_v2_beam_v2_step_tools_v1",
    "data_research_runtime_portfolio_v2_e1",
    "data_research_runtime_portfolio_v2_e2",
    "data_research_runtime_portfolio_v2_e3",
    "data_research_runtime_portfolio_v2_e4",
    "data_research_runtime_portfolio_v2_e5",
    "data_research_runtime_portfolio_v2_e6",
    "data_research_runtime_consensus_v1",
    "data_research_runtime_expert_cards",
    "data_research_runtime_random_expert_cards",
    "data_research_runtime_wrong_domain_expert_cards",
]
DEFAULT_DATA_CACHE_MODES = {
    "data_bare",
    "data_raw_with_data",
    "data_strong_prompt",
    "data_python_tool",
    "data_research_runtime",
    "data_research_runtime_portfolio_v2",
}
BASELINE_DATA_CACHE_MODES = {"data_bare", "data_raw_with_data", "data_strong_prompt", "data_python_tool"}
DATA_MODE_CACHE_VERSION = "data-mode-cache-v3"


def _portfolio_variant_config(mode: str) -> PortfolioVariantConfig:
    mapping = {
        "data_research_runtime_portfolio_v2_e1": PortfolioVariantConfig("portfolio_v2_e1", alternate_self_risk_check=True),
        "data_research_runtime_portfolio_v2_e2": PortfolioVariantConfig("portfolio_v2_e2", compiler_conflict_margin=True),
        "data_research_runtime_portfolio_v2_e3": PortfolioVariantConfig("portfolio_v2_e3", boolean_forced_compiler=True),
        "data_research_runtime_portfolio_v2_e4": PortfolioVariantConfig("portfolio_v2_e4", negation_polarity_check=True),
        "data_research_runtime_portfolio_v2_e5": PortfolioVariantConfig("portfolio_v2_e5", mean_denominator_guard=True),
        "data_research_runtime_portfolio_v2_e6": PortfolioVariantConfig("portfolio_v2_e6", sql_dual_verifier=True),
    }
    if mode == "data_research_runtime_portfolio_v1":
        return PortfolioVariantConfig("portfolio_v1")
    if mode == "data_research_runtime_portfolio_v2_beam_v1":
        return PortfolioVariantConfig("portfolio_v2_beam_v1")
    if mode == "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1":
        return PortfolioVariantConfig("portfolio_v2_beam_v1_multisupport_audit_v1", multisupport_audit=True)
    if mode == "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1":
        return PortfolioVariantConfig(
            "portfolio_v2_beam_v1_multisupport_audit_v1_1",
            multisupport_audit=True,
            multisupport_audit_null_answer=True,
        )
    if mode == "data_research_runtime_portfolio_v2_beam_v2":
        return PortfolioVariantConfig("portfolio_v2_beam_v2", beam_fragile_clean_multisupport=True)
    if mode == "data_research_runtime_portfolio_v2_beam_v3":
        return PortfolioVariantConfig(
            "portfolio_v2_beam_v3",
            beam_fragile_clean_multisupport=True,
            beam_clean_multisupport_diagnostic_only=True,
        )
    if mode == "data_research_runtime_portfolio_v2_beam_v4":
        return PortfolioVariantConfig(
            "portfolio_v2_beam_v4",
            beam_fragile_clean_multisupport=True,
            beam_clean_multisupport_diagnostic_only=True,
            compiler_veto_simple_alternate=True,
        )
    if mode == "data_research_runtime_portfolio_v2_beam_v2_step_tools_v1":
        return PortfolioVariantConfig("portfolio_v2_beam_v2_step_tools_v1", beam_fragile_clean_multisupport=True)
    if mode in {"data_research_runtime_portfolio_v2", *PORTFOLIO_VARIANT_MODES}:
        return mapping.get(mode, PortfolioVariantConfig("portfolio_v2"))
    return PortfolioVariantConfig("none")


def run_data_mode(mode: str, model, cfg: HarnessConfig, output_dir: str | Path) -> dict:
    examples = load_data_analysis_dataset(cfg.dataset_path, cfg.max_examples)
    out = Path(output_dir) / mode
    out.mkdir(parents=True, exist_ok=True)
    cache_metadata = _data_mode_cache_metadata(mode, cfg, examples) if _data_mode_cache_enabled(mode, cfg) else None
    if cache_metadata:
        cached_metrics = _materialize_data_mode_cache(cache_metadata, out)
        if cached_metrics is not None:
            return cached_metrics
        recovered_metrics = _recover_data_mode_cache_from_existing_runs(cache_metadata, out)
        if recovered_metrics is not None:
            return recovered_metrics
    _ensure_mode_output_is_new(out)
    predictions = []
    trace_rows = []
    iterator = tqdm(examples, desc=mode, unit="problem", dynamic_ncols=True, leave=True) if tqdm else examples
    for ex in iterator:
        state = run_data_example(mode, model, cfg, ex)
        prediction = prediction_from_data_state(state)
        trace_row = {"problem_id": ex.id, "trace_events": state.get("trace_events", [])}
        predictions.append(prediction)
        trace_rows.append(trace_row)
        append_jsonl(out / "predictions.jsonl", [prediction])
        append_jsonl(out / "traces.jsonl", [trace_row])
        write_data_problem_report(output_dir, mode, state)
    metrics = aggregate_data_metrics(predictions)
    write_json(out / "metrics.json", metrics)
    (out / "summary.md").write_text(f"# {mode}\n\n```json\n{json.dumps(metrics, indent=2)}\n```\n", encoding="utf-8")
    if cache_metadata:
        _store_data_mode_cache(cache_metadata, out, predictions, trace_rows, metrics)
    return metrics


def run_data_ablation(model, cfg: HarnessConfig, modes: list[str], output_dir: str | Path) -> dict:
    combined = {mode: run_data_mode(mode, model, cfg, output_dir) for mode in modes}
    _write_data_run_manifest(cfg, modes, output_dir)
    write_data_run_report(output_dir, combined, cfg.model_name, cfg.max_examples)
    return combined


def _ensure_mode_output_is_new(out: Path) -> None:
    stale = [name for name in ("predictions.jsonl", "traces.jsonl", "metrics.json", "summary.md") if (out / name).exists()]
    if stale:
        raise FileExistsError(
            f"Refusing to append to existing data-analysis mode output {out}. "
            f"Found {stale}. Use a fresh --output directory or rely on validated baseline cache/recovery."
        )


def _write_data_run_manifest(cfg: HarnessConfig, modes: list[str], output_dir: str | Path) -> None:
    run = Path(output_dir)
    examples = load_data_analysis_dataset(cfg.dataset_path, cfg.max_examples)
    manifest = {
        "manifest_version": 1,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "benchmark_type": "data_analysis",
        "model": {
            "backend": cfg.model_backend,
            "name": cfg.model_name,
            "base_url": cfg.base_url,
            "temperature": cfg.temperature,
            "max_tokens": cfg.max_tokens,
        },
        "dataset": {
            "path": _path_fingerprint(Path(cfg.dataset_path).expanduser()),
            "split": cfg.split,
            "max_examples": cfg.max_examples,
            "task_ids": [example.id for example in examples],
            "data_files": [_path_fingerprint(path) for path in sorted({file for example in examples for file in example.data_files})],
        },
        "modes": modes,
        "mode_outputs": {mode: _mode_output_manifest(run / mode) for mode in modes},
        "config": _safe_config_payload(cfg),
        "hashes": {
            "config_hash": _hash_json(_safe_config_payload(cfg)),
            "source_hash": _source_hash(
                [
                    "src/langgraph_math_research_agent/data_analysis/runtime.py",
                    "src/langgraph_math_research_agent/data_analysis/scoring.py",
                    "src/langgraph_math_research_agent/data_analysis/datasets.py",
                    "src/langgraph_math_research_agent/data_analysis/playbook_engine.py",
                    "src/langgraph_math_research_agent/data_analysis/playbooks/*.md",
                    "src/langgraph_math_research_agent/data_analysis/query_compiler.py",
                    "src/langgraph_math_research_agent/data_analysis/semantic_checks.py",
                    "src/langgraph_math_research_agent/data_analysis/grounding_probe.py",
                    "src/langgraph_math_research_agent/data_analysis/step_planner.py",
                    "src/langgraph_math_research_agent/data_analysis/step_validator.py",
                    "src/langgraph_math_research_agent/data_analysis/code_runner.py",
                    "src/langgraph_math_research_agent/data_analysis/artifacts.py",
                    "src/langgraph_math_research_agent/data_analysis/metrics.py",
                ]
            ),
            "git_commit": _git_commit(),
            "git_dirty": _git_dirty(),
        },
        "tool_limits": {
            "max_runtime_sec_per_problem": cfg.max_runtime_sec_per_problem,
            "max_llm_calls_per_problem": cfg.max_llm_calls_per_problem,
            "max_tool_calls_per_problem": cfg.max_tool_calls_per_problem,
        },
        "contamination_assessment": {
            "risk": "medium_high",
            "reason": "DataBench is public; task targets are used only for post-hoc scoring.",
            "web_search_allowed": False,
            "targets_in_runtime": False,
        },
    }
    write_json(run / "run_manifest.json", manifest)


def _mode_output_manifest(mode_dir: Path) -> dict[str, Any]:
    cache_path = mode_dir / "baseline_cache.json"
    data_mode_cache_path = mode_dir / "data_mode_cache.json"
    cache_status = {"cache_hit": False, "cache_key": None, "cache_dir": None}
    if data_mode_cache_path.exists():
        cache_path = data_mode_cache_path
    if cache_path.exists():
        try:
            cache_status.update(json.loads(cache_path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            cache_status["cache_error"] = "invalid_data_mode_cache_json"
    predictions = mode_dir / "predictions.jsonl"
    traces = mode_dir / "traces.jsonl"
    return {
        "path": str(mode_dir),
        "prediction_count": _jsonl_count(predictions),
        "trace_count": _jsonl_count(traces),
        "metrics": _path_fingerprint(mode_dir / "metrics.json"),
        "predictions": _path_fingerprint(predictions),
        "traces": _path_fingerprint(traces),
        "cache": cache_status,
    }


def _jsonl_count(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def _safe_config_payload(cfg: HarnessConfig) -> dict[str, Any]:
    payload = asdict(cfg)
    payload["api_key"] = "***" if payload.get("api_key") else None
    return payload


def _hash_json(payload: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _source_hash(relative_paths: list[str]) -> str:
    root = _project_root()
    digest = hashlib.sha256()
    for relative in relative_paths:
        paths = sorted(root.glob(relative)) if any(ch in relative for ch in "*?[") else [root / relative]
        if not paths:
            digest.update(relative.encode("utf-8"))
            continue
        for path in paths:
            digest.update(str(path.relative_to(root)).encode("utf-8"))
            if path.exists():
                digest.update(path.read_bytes())
    return digest.hexdigest()


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=_project_root(), text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


def _git_dirty() -> bool | None:
    try:
        return bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=_project_root(), text=True, stderr=subprocess.DEVNULL).strip())
    except Exception:
        return None


def _data_mode_cache_enabled(mode: str, cfg: HarnessConfig) -> bool:
    if cfg.extra.get("disable_data_mode_cache") or cfg.extra.get("disable_data_baseline_cache"):
        return False
    configured = cfg.extra.get("data_cache_modes")
    if configured is None:
        configured = cfg.extra.get("data_baseline_cache_modes")
    if configured is None:
        enabled_modes = set(DEFAULT_DATA_CACHE_MODES)
    elif isinstance(configured, str):
        enabled_modes = {item.strip() for item in configured.split(",") if item.strip()}
    else:
        enabled_modes = {str(item).strip() for item in configured if str(item).strip()}
    extra_modes = cfg.extra.get("data_extra_cache_modes")
    if isinstance(extra_modes, str):
        enabled_modes.update(item.strip() for item in extra_modes.split(",") if item.strip())
    elif extra_modes:
        enabled_modes.update(str(item).strip() for item in extra_modes if str(item).strip())
    disabled_modes = cfg.extra.get("data_no_cache_modes")
    if isinstance(disabled_modes, str):
        enabled_modes.difference_update(item.strip() for item in disabled_modes.split(",") if item.strip())
    elif disabled_modes:
        enabled_modes.difference_update(str(item).strip() for item in disabled_modes if str(item).strip())
    return mode in enabled_modes


def _data_mode_cache_metadata(mode: str, cfg: HarnessConfig, examples: list[DataAnalysisExample]) -> dict[str, Any]:
    cache_root = _data_mode_cache_root(cfg)
    payload = {
        "cache_version": DATA_MODE_CACHE_VERSION,
        "cache_scope": "data_mode",
        "mode": mode,
        "benchmark_type": "data_analysis",
        "model_backend": cfg.model_backend,
        "model_name": cfg.model_name,
        "temperature": cfg.temperature,
        "max_tokens": cfg.max_tokens,
        "random_seed": cfg.random_seed,
        "max_examples": cfg.max_examples,
        "max_runtime_sec_per_problem": cfg.max_runtime_sec_per_problem,
        "max_llm_calls_per_problem": cfg.max_llm_calls_per_problem,
        "max_tool_calls_per_problem": cfg.max_tool_calls_per_problem,
        "dataset_path": _path_fingerprint(Path(cfg.dataset_path).expanduser()),
        "task_ids": [example.id for example in examples],
        "data_files": [_path_fingerprint(path) for path in sorted({file for example in examples for file in example.data_files})],
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:24]
    return {
        "cache_key": digest,
        "cache_dir": str(cache_root / mode / digest),
        "recovery_runs_dir": str(
            Path(
                str(
                    cfg.extra.get("data_mode_recovery_runs_dir")
                    or cfg.extra.get("data_baseline_recovery_runs_dir")
                    or (_project_root() / "runs")
                )
            )
            .expanduser()
            .resolve()
        ),
        "payload": payload,
    }


def _data_mode_cache_root(cfg: HarnessConfig) -> Path:
    configured = (
        cfg.extra.get("data_mode_cache_dir")
        or cfg.extra.get("data_baseline_cache_dir")
        or os.environ.get("LANGGRAPH_MATH_DATA_MODE_CACHE")
        or os.environ.get("LANGGRAPH_MATH_DATA_BASELINE_CACHE")
    )
    if configured:
        return Path(str(configured)).expanduser().resolve()
    return _project_root() / ".cache" / "data_modes"


def _path_fingerprint(path: Path) -> dict[str, Any]:
    resolved = path.expanduser().resolve()
    try:
        stat = resolved.stat()
    except FileNotFoundError:
        return {"path": str(resolved), "exists": False}
    return {
        "path": str(resolved),
        "exists": True,
        "size": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
    }


def _materialize_data_mode_cache(cache_metadata: dict[str, Any], out: Path) -> dict | None:
    cache_dir = Path(cache_metadata["cache_dir"])
    metadata_path = cache_dir / "cache_metadata.json"
    metrics_path = cache_dir / "metrics.json"
    if not (cache_dir / "COMPLETE").exists() or not metadata_path.exists() or not metrics_path.exists():
        return None
    try:
        cached = json.loads(metadata_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    if cached.get("payload") != cache_metadata.get("payload"):
        return None
    out.mkdir(parents=True, exist_ok=True)
    for filename in ("predictions.jsonl", "traces.jsonl", "metrics.json", "summary.md"):
        source = cache_dir / filename
        if source.exists():
            shutil.copy2(source, out / filename)
    source_reports = cache_dir / "reports"
    if source_reports.exists():
        target_reports = out / "reports"
        if target_reports.exists():
            shutil.rmtree(target_reports)
        shutil.copytree(source_reports, target_reports)
    hit_metadata = {
        "cache_hit": True,
        "cache_key": cache_metadata["cache_key"],
        "cache_dir": str(cache_dir),
        "mode": cache_metadata["payload"]["mode"],
        "cache_scope": cache_metadata["payload"].get("cache_scope", "data_mode"),
    }
    write_json(out / "baseline_cache.json", hit_metadata)
    write_json(out / "data_mode_cache.json", hit_metadata)
    return json.loads(metrics_path.read_text(encoding="utf-8"))


def _recover_data_mode_cache_from_existing_runs(cache_metadata: dict[str, Any], out: Path) -> dict | None:
    runs_root = Path(cache_metadata["recovery_runs_dir"])
    if not runs_root.exists():
        return None
    mode = str(cache_metadata["payload"]["mode"])
    candidates = sorted(
        runs_root.glob(f"*/{mode}/predictions.jsonl"),
        key=lambda path: path.stat().st_mtime_ns,
        reverse=True,
    )
    for prediction_path in candidates:
        run_mode_dir = prediction_path.parent
        if run_mode_dir.resolve() == out.resolve():
            continue
        if _existing_data_mode_output_matches(run_mode_dir, cache_metadata):
            _store_data_mode_cache_from_directory(cache_metadata, run_mode_dir)
            return _materialize_data_mode_cache(cache_metadata, out)
    return None


def _existing_data_mode_output_matches(run_mode_dir: Path, cache_metadata: dict[str, Any]) -> bool:
    predictions_path = run_mode_dir / "predictions.jsonl"
    metrics_path = run_mode_dir / "metrics.json"
    if not predictions_path.exists() or not metrics_path.exists():
        return False
    predictions = _read_jsonl(predictions_path)
    payload = cache_metadata["payload"]
    task_ids = payload.get("task_ids", [])
    if len(predictions) != len(task_ids):
        return False
    if [str(row.get("problem_id")) for row in predictions] != [str(task_id) for task_id in task_ids]:
        return False
    mode = payload.get("mode")
    model_name = payload.get("model_name")
    if any(row.get("mode") != mode for row in predictions):
        return False
    if any(row.get("model_name") not in {None, model_name} for row in predictions):
        return False
    expected_files = sorted(
        str(item.get("path"))
        for item in payload.get("data_files", [])
        if isinstance(item, dict) and item.get("exists")
    )
    seen_files = sorted({str(path) for row in predictions for path in row.get("data_files", [])})
    return seen_files == expected_files


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _store_data_mode_cache_from_directory(cache_metadata: dict[str, Any], run_mode_dir: Path) -> None:
    cache_dir = Path(cache_metadata["cache_dir"])
    tmp = cache_dir.with_name(f"{cache_dir.name}.tmp-{uuid4().hex}")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    for filename in ("predictions.jsonl", "traces.jsonl", "metrics.json", "summary.md"):
        source = run_mode_dir / filename
        if source.exists():
            shutil.copy2(source, tmp / filename)
    reports = run_mode_dir / "reports"
    if reports.exists():
        shutil.copytree(reports, tmp / "reports")
    write_json(
        tmp / "cache_metadata.json",
        {
            "cache_hit": False,
            "cache_key": cache_metadata["cache_key"],
            "payload": cache_metadata["payload"],
            "recovered_from": str(run_mode_dir),
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
    )
    (tmp / "COMPLETE").write_text("ok\n", encoding="utf-8")
    cache_dir.parent.mkdir(parents=True, exist_ok=True)
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
    tmp.replace(cache_dir)


def _store_data_mode_cache(
    cache_metadata: dict[str, Any],
    out: Path,
    predictions: list[dict],
    trace_rows: list[dict],
    metrics: dict,
) -> None:
    cache_dir = Path(cache_metadata["cache_dir"])
    tmp = cache_dir.with_name(f"{cache_dir.name}.tmp-{uuid4().hex}")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    append_jsonl(tmp / "predictions.jsonl", predictions)
    append_jsonl(tmp / "traces.jsonl", trace_rows)
    write_json(tmp / "metrics.json", metrics)
    (tmp / "summary.md").write_text(f"# {cache_metadata['payload']['mode']}\n\n```json\n{json.dumps(metrics, indent=2)}\n```\n", encoding="utf-8")
    reports = out / "reports"
    if reports.exists():
        shutil.copytree(reports, tmp / "reports")
    write_json(
        tmp / "cache_metadata.json",
        {
            "cache_hit": False,
            "cache_key": cache_metadata["cache_key"],
            "payload": cache_metadata["payload"],
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
    )
    (tmp / "COMPLETE").write_text("ok\n", encoding="utf-8")
    cache_dir.parent.mkdir(parents=True, exist_ok=True)
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
    tmp.replace(cache_dir)


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _build_playbook_artifact(playbook_selection: dict[str, Any], playbook_context: str) -> dict[str, Any]:
    return {
        "artifact_id": "playbooks:selection",
        "artifact_type": "PlaybookSelectionArtifact",
        "control": playbook_selection.get("control", "none"),
        "task_types": (playbook_selection.get("task_type_report") or {}).get("task_types", []),
        "selected_playbook_ids": playbook_selection.get("selected_playbook_ids", []),
        "context_chars": len(playbook_context),
        "reason": playbook_selection.get("reason"),
        "warning": "Playbooks are target-free procedural obligations, not evidence.",
    }


def run_data_example(mode: str, model, cfg: HarnessConfig, ex: DataAnalysisExample) -> dict[str, Any]:
    started = time.perf_counter()
    expected_answer_type = infer_expected_answer_type(ex.question, ex.metadata)
    portfolio_variant_config = _portfolio_variant_config(mode)
    artifacts = build_dataset_artifacts(ex.data_files)
    research_artifacts: list[dict[str, Any]] = []
    compiler_candidates = []
    compiler_results = []
    compiler_selection = {
        "selected": False,
        "answer": None,
        "basis": "not_run",
        "confidence": 0.0,
        "selected_candidate_ids": [],
        "rejected_candidate_ids": [],
        "reason": "Compiler not enabled.",
    }
    analysis_plan = None
    expert_card_retrieval = {"control": "none", "cards": [], "scores": {}, "reason": "disabled"}
    expert_card_context = ""
    task_type_report = classify_data_task(ex.question, artifacts).to_dict()
    playbook_selection = {
        "control": "none",
        "playbooks": [],
        "selected_playbook_ids": [],
        "scores": {},
        "reason": "disabled",
        "task_type_report": task_type_report,
    }
    playbook_context = ""
    playbook_obligation_report = {
        "passed": True,
        "selected_playbook_ids": [],
        "passed_obligations": [],
        "failed_obligations": [],
        "repair_hints": [],
        "details": {"reason": "playbooks_disabled"},
    }
    playbook_repair_triggered = False
    step_tools_enabled = mode in STEP_TOOLS_CONTEXT_MODES
    grounding_probe: dict[str, Any] = {}
    grounding_probe_context = ""
    step_plan: dict[str, Any] = {}
    step_plan_context = ""
    step_tool_context = ""
    step_outputs: dict[str, Any] = {}
    step_validation_report = {
        "step_validation_passed": True,
        "failed_steps": [],
        "warnings": [],
        "critical": False,
        "required_operation_passed": True,
        "filter_row_count": None,
        "step_outputs_present": False,
    }
    if step_tools_enabled:
        grounding_probe_obj = build_grounding_probe(ex.question, ex.data_files, artifacts)
        grounding_probe = grounding_probe_obj.to_dict()
        grounding_probe_context = build_grounding_probe_context(grounding_probe, max_chars=1200)
        step_plan_obj = build_step_plan(ex.question, artifacts, grounding_probe)
        step_plan = step_plan_obj.to_dict()
        step_plan_context = build_step_plan_context(step_plan, max_chars=900)
        step_tool_context = _step_tool_prompt_context(grounding_probe_context, step_plan_context)
        research_artifacts.extend([grounding_probe, step_plan])
        artifacts.extend([grounding_probe, step_plan])
    if mode in RESEARCH_DATA_MODES:
        analysis_plan = build_analysis_plan(ex.question, artifacts)
        research_artifacts.append(analysis_plan)
        artifacts.append(analysis_plan)
        if mode in PLAYBOOK_DATA_MODES:
            playbook_control = PLAYBOOK_CONTROLS[mode]
            playbook_retrieval = select_playbooks(ex.question, artifacts, control=playbook_control, max_playbooks=2)
            playbook_selection = playbook_retrieval.to_dict()
            task_type_report = playbook_selection.get("task_type_report", task_type_report)
            playbook_context = build_playbook_context(playbook_selection, max_chars=900)
            playbook_artifact = _build_playbook_artifact(playbook_selection, playbook_context)
            research_artifacts.append(playbook_artifact)
            artifacts.append(playbook_artifact)
        expert_control = EXPERT_CARD_CONTROLS.get(mode, "none")
        expert_card_retrieval = retrieve_expert_cards(ex.question, control=expert_control, max_cards=2)
        expert_card_context = build_expert_card_context(expert_card_retrieval.get("cards", []), max_chars=1100)
        if expert_card_context:
            expert_artifact = build_expert_cards_artifact(expert_card_retrieval, expert_card_context)
            research_artifacts.append(expert_artifact)
            artifacts.append(expert_artifact)
    if mode in COMPILER_DATA_MODES:
        candidates = compile_query_candidates(ex.question, ex.data_files, artifacts, max_candidates=5)
        compiler_candidates = [candidate.to_dict() for candidate in candidates]
        executed = [
            execute_query_candidate(candidate, timeout_sec=min(20, cfg.max_runtime_sec_per_problem), cwd=_common_cwd(ex.data_files))
            for candidate in candidates
        ]
        compiler_results = [result.to_dict() for result in executed]
        compiler_selection = select_compiler_evidence(
            executed,
            expected_answer_type,
            conflict_margin=portfolio_variant_config.compiler_conflict_margin,
            boolean_forced=portfolio_variant_config.boolean_forced_compiler,
        ).to_dict()
        compiler_artifacts = build_compiler_artifacts(
            candidates=compiler_candidates,
            results=compiler_results,
            selection=compiler_selection,
        )
        research_artifacts.extend(compiler_artifacts)
        artifacts.extend(compiler_artifacts)
    solver_artifacts = artifacts
    if mode in {"data_research_runtime_compiler", *PORTFOLIO_DATA_MODES, *PORTFOLIO_BEAM_DATA_MODES, *BEAM_REPAIR_DATA_MODES}:
        solver_artifacts = [
            artifact
            for artifact in artifacts
            if not str(artifact.get("artifact_type", "")).startswith("Compiler")
        ]
    artifact_context = build_artifact_context(solver_artifacts)
    trace_events = [
        {"node_id": "data_intake", "details": {"data_files": [str(path) for path in ex.data_files]}},
        {"node_id": "data_artifact_builder", "details": {"artifact_count": len(artifacts)}},
    ]
    if analysis_plan:
        trace_events.append({"node_id": "data_analysis_planner", "details": {"plan": analysis_plan}})
    if step_tools_enabled:
        trace_events.append({"node_id": "data_grounding_probe", "details": grounding_probe})
        trace_events.append({"node_id": "data_step_planner", "details": step_plan})
    if playbook_context:
        trace_events.append(
            {
                "node_id": "data_playbook_selector",
                "details": {
                    "control": playbook_selection.get("control"),
                    "task_types": task_type_report.get("task_types", []),
                    "playbook_ids": playbook_selection.get("selected_playbook_ids", []),
                    "context_chars": len(playbook_context),
                    "reason": playbook_selection.get("reason"),
                },
            }
        )
    if expert_card_context:
        trace_events.append(
            {
                "node_id": "data_expert_card_retriever",
                "details": {
                    "control": expert_card_retrieval.get("control"),
                    "card_ids": [card.get("card_id") for card in expert_card_retrieval.get("cards", [])],
                    "context_chars": len(expert_card_context),
                },
            }
        )
    if mode in COMPILER_DATA_MODES:
        trace_events.append(
            {
                "node_id": "data_query_compiler",
                "details": {
                    "candidate_count": len(compiler_candidates),
                    "execution_success_count": sum(1 for result in compiler_results if result.get("status") == "passed"),
                    "selection": compiler_selection,
                },
            }
        )
    llm_calls = 0
    tool_calls = []
    raw_output = ""
    verification_raw_output = ""
    final_answer = None
    analysis_code = None
    verification_code = None
    repair_raw_output = ""
    repair_code = None
    repair_attempted = False
    repair_success = False
    simple_alternate_raw_output = ""
    simple_alternate_code = None
    simple_alternate_attempted = False
    simple_alternate_result = {"status": "not_run", "answer": None}
    semantic_risk_report = {"flags": [], "severity": "none", "reasons": [], "fragile_question": False, "critical": False}
    portfolio_selection = {
        "selected_source": "runtime",
        "overrode": False,
        "reason": "not_portfolio_mode",
        "candidate_count": 0,
        "previous_answer": None,
        "selected_answer": None,
        "selected_evidence_ids": [],
        "rejected_evidence_ids": [],
    }
    sql_verifier_result = {
        "attempted": False,
        "status": "not_run",
        "answer": None,
        "agrees_with_selected": None,
        "reason": "not_sql_variant",
    }
    consensus_results: list[dict[str, Any]] = []
    consensus_selection = {
        "attempted": False,
        "selected": False,
        "overrode": False,
        "selected_source": "runtime",
        "reason": "not_consensus_mode",
        "trigger_reason": "not_consensus_mode",
        "candidate_count": 0,
        "valid_candidate_count": 0,
        "agreement_count": 0,
        "previous_answer": None,
        "selected_answer": None,
        "selection_basis": None,
        "evidence_tier": None,
        "selected_evidence_ids": [],
        "rejected_evidence_ids": [],
    }
    beam_results: list[dict[str, Any]] = []
    beam_selection = {
        "attempted": False,
        "selected": False,
        "overrode": False,
        "selected_source": "runtime",
        "reason": "not_beam_mode",
        "trigger_reason": "not_beam_mode",
        "candidate_count": 0,
        "valid_candidate_count": 0,
        "answer_group_count": 0,
        "winning_group_size": 0,
        "previous_answer": None,
        "selected_answer": None,
        "selection_basis": None,
        "evidence_tier": None,
        "selected_evidence_ids": [],
        "rejected_evidence_ids": [],
        "pruned_candidate_ids": [],
    }
    multisupport_audit_report = {
        "applicable": False,
        "risk_level": "none",
        "flags": [],
        "reasons": [],
        "demote_multi_support": False,
        "trigger_repair": False,
        "audit_confidence": 0.0,
        "inspected_evidence_basis": "not_multisupport_audit_mode",
    }
    multisupport_audit_selection = {
        "triggered": False,
        "demoted": False,
        "repair_triggered": False,
        "repair_selected": False,
        "selected_source": "runtime",
        "previous_answer": None,
        "selected_answer": None,
        "reason": "not_multisupport_audit_mode",
    }
    failed_only_repair_selection = {
        "attempted": False,
        "selected": False,
        "basis": "not_failed_only_mode",
        "reason": "not_failed_only_mode",
        "previous_answer": None,
        "selected_answer": None,
        "selected_evidence_ids": [],
        "rejected_evidence_ids": [],
    }
    correlated_verification_risk = False
    execution = {"status": "not_run", "answer": None}
    verification = {"status": "not_run", "answer": None}
    evidence_basis = "llm_only"
    evidence_tier = "unverified"
    selected_evidence_ids: list[str] = []
    rejected_evidence_ids: list[str] = []
    hypotheses: list[dict[str, Any]] = []
    independent_verification_passed = False

    if mode == "data_bare":
        prompt = _bare_data_prompt(ex)
        raw_output = model.invoke(prompt).content
        llm_calls += 1
        final_answer = normalize_data_final_answer(ex.question, _extract_data_answer(raw_output), expected_answer_type)["answer"]
        trace_events.append({"node_id": "data_bare", "details": {"answer": final_answer}})
    elif mode == "data_raw_with_data":
        prompt = _raw_with_data_prompt(ex, artifact_context)
        raw_output = model.invoke(prompt).content
        llm_calls += 1
        final_answer = normalize_data_final_answer(ex.question, _extract_data_answer(raw_output), expected_answer_type)["answer"]
        trace_events.append({"node_id": "data_raw_with_data", "details": {"answer": final_answer}})
    elif mode == "data_strong_prompt":
        prompt = _strong_prompt(ex, artifact_context)
        raw_output = model.invoke(prompt).content
        llm_calls += 1
        final_answer = normalize_data_final_answer(ex.question, _extract_data_answer(raw_output), expected_answer_type)["answer"]
        trace_events.append({"node_id": "data_strong_prompt", "details": {"answer": final_answer}})
    elif mode == "data_query_compiler_only":
        final_answer = compiler_selection.get("answer")
        if final_answer is not None:
            final_answer = normalize_data_final_answer(ex.question, final_answer, expected_answer_type)["answer"]
        if compiler_selection.get("selected"):
            selected_evidence_ids = ["compiler:selection"]
            evidence_basis = str(compiler_selection.get("basis") or "compiler_selected")
            evidence_tier = "finite_support"
        else:
            evidence_basis = str(compiler_selection.get("basis") or "compiler_no_selection")
            evidence_tier = "unverified"
        tool_calls.extend(
            {"tool": "query_compiler", "status": result.get("status"), "candidate_id": result.get("candidate_id")}
            for result in compiler_results
        )
    elif mode in {"data_python_tool", *RESEARCH_DATA_MODES}:
        prompt = _code_prompt(
            ex,
            artifact_context,
            mode in RESEARCH_DATA_MODES,
            expert_card_context=expert_card_context,
            playbook_context=playbook_context,
            step_tool_context=step_tool_context,
        )
        raw_output = model.invoke(prompt).content
        llm_calls += 1
        analysis_code = _extract_json_field(raw_output, "python_code") or _extract_json_field(raw_output, "code") or extract_python_code(raw_output)
        if analysis_code:
            execution = run_python_code(analysis_code, timeout_sec=min(20, cfg.max_runtime_sec_per_problem), cwd=_common_cwd(ex.data_files))
            tool_calls.append({"tool": "python", "status": execution.get("status"), "stdout": execution.get("stdout"), "stderr": execution.get("stderr")})
            primary_validation = normalize_data_final_answer(ex.question, execution.get("answer"), expected_answer_type)
            execution["answer"] = primary_validation["answer"]
            final_answer = execution.get("answer")
        else:
            execution = {"status": "no_code", "answer": None, "stdout": "", "stderr": ""}
            primary_validation = normalize_data_final_answer(ex.question, _extract_data_answer(raw_output), expected_answer_type)
            final_answer = primary_validation["answer"]
        if mode in PLAYBOOK_DATA_MODES:
            playbook_obligation_report = evaluate_playbook_obligations(
                playbook_selection,
                analysis_code,
                None,
                execution,
            ).to_dict()
        primary_needs_repair = _should_repair_primary(execution, primary_validation)
        playbook_needs_repair = mode in PLAYBOOK_DATA_MODES and not playbook_obligation_report.get("passed", True)
        if mode in RESEARCH_DATA_MODES and (primary_needs_repair or playbook_needs_repair):
            repair_attempted = True
            playbook_repair_triggered = bool(playbook_needs_repair and not primary_needs_repair)
            repair_prompt = _repair_code_prompt(
                ex,
                artifact_context,
                analysis_code=analysis_code,
                execution=execution,
                expected_answer_type=expected_answer_type,
                expert_card_context=expert_card_context,
                playbook_context=playbook_context,
                playbook_obligation_report=playbook_obligation_report,
                step_tool_context=step_tool_context,
            )
            repair_raw_output = model.invoke(repair_prompt).content
            raw_output = f"{raw_output}\n\n--- repair response ---\n{repair_raw_output}"
            llm_calls += 1
            repair_code = _extract_json_field(repair_raw_output, "python_code") or _extract_json_field(repair_raw_output, "code") or extract_python_code(repair_raw_output)
            if repair_code:
                repair_execution = run_python_code(repair_code, timeout_sec=min(20, cfg.max_runtime_sec_per_problem), cwd=_common_cwd(ex.data_files))
                repair_validation = normalize_data_final_answer(ex.question, repair_execution.get("answer"), expected_answer_type)
                repair_execution["answer"] = repair_validation["answer"]
                tool_calls.append(
                    {
                        "tool": "python_repair",
                        "status": repair_execution.get("status"),
                        "stdout": repair_execution.get("stdout"),
                        "stderr": repair_execution.get("stderr"),
                    }
                )
                if repair_execution.get("status") == "passed" and _candidate_type_valid(repair_validation):
                    analysis_code = repair_code
                    execution = repair_execution
                    primary_validation = repair_validation
                    final_answer = execution.get("answer")
                    repair_success = True
        if step_tools_enabled:
            step_outputs = extract_step_outputs(execution.get("stdout", ""))
            step_validation_report = validate_step_outputs(
                ex.question,
                step_plan,
                grounding_probe,
                analysis_code,
                execution,
            ).to_dict()
            trace_events.append(
                {
                    "node_id": "data_step_validator",
                    "details": step_validation_report,
                }
            )
        code_artifact = build_code_artifact(analysis_code, status=execution.get("status", "not_run"))
        result_artifact = build_result_artifact(execution)
        artifacts.extend([code_artifact, result_artifact])
        primary_valid = _candidate_type_valid(primary_validation)
        selected_evidence_ids = [result_artifact["artifact_id"]] if execution.get("status") == "passed" and primary_valid else []
        evidence_basis = "executed_primary_code" if execution.get("status") == "passed" and primary_valid else "llm_or_failed_code"
        evidence_tier = "finite_support" if execution.get("status") == "passed" and final_answer and primary_valid else "unverified"

        if mode in RESEARCH_DATA_MODES:
            research_artifacts.extend([code_artifact, result_artifact])
            verification_prompt = _verification_code_prompt(
                ex,
                artifact_context,
                analysis_code=analysis_code,
                execution=execution,
                expert_card_context=expert_card_context,
                playbook_context=playbook_context,
                step_tool_context=step_tool_context,
            )
            verification_raw_output = model.invoke(verification_prompt).content
            raw_output = f"{raw_output}\n\n--- independent verification response ---\n{verification_raw_output}"
            llm_calls += 1
            verification_code = (
                _extract_json_field(verification_raw_output, "verification_code")
                or _extract_json_field(verification_raw_output, "python_code")
                or _extract_json_field(verification_raw_output, "code")
                or extract_python_code(verification_raw_output)
            )
            if verification_code:
                verification = run_python_code(verification_code, timeout_sec=min(20, cfg.max_runtime_sec_per_problem), cwd=_common_cwd(ex.data_files))
                verification_validation = normalize_data_final_answer(ex.question, verification.get("answer"), expected_answer_type)
                verification["answer"] = verification_validation["answer"]
                tool_calls.append(
                    {
                        "tool": "python_verification",
                        "status": verification.get("status"),
                        "stdout": verification.get("stdout"),
                        "stderr": verification.get("stderr"),
                    }
                )
            verification_validation = normalize_data_final_answer(ex.question, verification.get("answer"), expected_answer_type)
            verification_valid = _candidate_type_valid(verification_validation)
            answer_match = (
                bool(primary_valid and verification_valid)
                and data_answers_equivalent(final_answer, verification.get("answer"))
                if verification.get("answer")
                else False
            )
            verification_artifact = build_verification_artifact(verification, primary_answer=final_answer, answer_match=answer_match)
            research_artifacts.append(verification_artifact)
            artifacts.append(verification_artifact)
            if mode in PLAYBOOK_DATA_MODES:
                playbook_obligation_report = evaluate_playbook_obligations(
                    playbook_selection,
                    analysis_code,
                    verification_code,
                    execution,
                ).to_dict()
                trace_events.append(
                    {
                        "node_id": "data_playbook_obligation_checker",
                        "details": playbook_obligation_report,
                    }
                )
            trace_events.append(
                {
                    "node_id": "data_verifier",
                    "details": {
                        "status": verification.get("status"),
                        "answer": verification.get("answer"),
                        "answer_match": answer_match,
                    },
                }
            )
            if verification.get("status") == "passed" and verification.get("answer"):
                independent_verification_passed = True
                if answer_match:
                    selected_evidence_ids = [result_artifact["artifact_id"], verification_artifact["artifact_id"]]
                    correlated_verification_risk = _correlated_verification_risk(
                        ex.question,
                        analysis_code,
                        verification_code,
                        expected_answer_type,
                    )
                    if correlated_verification_risk:
                        evidence_basis = "correlated_verification_agreement"
                        evidence_tier = "finite_support"
                    else:
                        evidence_basis = "primary_and_independent_verification_agree"
                        evidence_tier = "multi_support"
                elif verification_valid and not primary_valid:
                    if execution.get("status") == "passed":
                        rejected_evidence_ids.append(result_artifact["artifact_id"])
                    selected_evidence_ids = [verification_artifact["artifact_id"]]
                    final_answer = verification.get("answer")
                    evidence_basis = "independent_verification_override"
                    evidence_tier = "finite_support"
                elif primary_valid and not verification_valid:
                    rejected_evidence_ids.append(verification_artifact["artifact_id"])
                    selected_evidence_ids = [result_artifact["artifact_id"]] if execution.get("status") == "passed" else []
                    evidence_basis = "executed_primary_code"
                    evidence_tier = "finite_support" if selected_evidence_ids else "unverified"
                elif not primary_valid and not verification_valid:
                    selected_evidence_ids = []
                    rejected_evidence_ids.extend([artifact_id for artifact_id in [result_artifact["artifact_id"], verification_artifact["artifact_id"]] if artifact_id not in rejected_evidence_ids])
                    evidence_basis = "answer_type_mismatch"
                    evidence_tier = "unverified"
                else:
                    rejected_evidence_ids.append(result_artifact["artifact_id"])
                    selected_evidence_ids = [verification_artifact["artifact_id"]]
                    final_answer = verification.get("answer")
                    evidence_basis = "independent_verification_override"
                    evidence_tier = "finite_support"
            primary_status = "verified" if evidence_tier == "multi_support" else ("refuted" if rejected_evidence_ids else ("supported" if evidence_tier == "finite_support" else "needs_check"))
            hypotheses.append(
                build_hypothesis_record(
                    answer=execution.get("answer"),
                    source="primary_analysis_code",
                    evidence_artifact_ids=[result_artifact["artifact_id"]],
                    verifier_status=primary_status,
                    contradiction_count=1 if rejected_evidence_ids else 0,
                )
            )
            if verification.get("answer"):
                hypotheses.append(
                    build_hypothesis_record(
                        answer=verification.get("answer"),
                        source="independent_verification_code",
                        evidence_artifact_ids=[verification_artifact["artifact_id"]],
                        verifier_status="verified" if independent_verification_passed else "needs_check",
                    )
                )
            if mode == "data_research_runtime_compiler" and compiler_selection.get("selected"):
                compiler_answer = normalize_data_final_answer(ex.question, compiler_selection.get("answer"), expected_answer_type)["answer"]
                compiler_matches_runtime = data_answers_equivalent(compiler_answer, final_answer)
                if compiler_matches_runtime and evidence_tier in {"finite_support", "multi_support"}:
                    selected_evidence_ids = list(dict.fromkeys([*selected_evidence_ids, "compiler:selection"]))
                    evidence_basis = "compiler_and_runtime_agree"
                    evidence_tier = "multi_support"
                    final_answer = compiler_answer
                elif compiler_answer and not compiler_matches_runtime:
                    rejected_evidence_ids.append("compiler:selection")
                hypotheses.append(
                    build_hypothesis_record(
                        answer=compiler_answer,
                        source="query_compiler",
                        evidence_artifact_ids=["compiler:selection"],
                        verifier_status="verified" if evidence_basis == "compiler_and_runtime_agree" else ("supported" if evidence_tier == "finite_support" and final_answer == compiler_answer else "needs_check"),
                        contradiction_count=1 if "compiler:selection" in rejected_evidence_ids else 0,
                    )
                )
            if mode in FAILED_ONLY_REPAIR_DATA_MODES:
                should_repair_failed_only = _should_run_failed_only_repair(
                    execution=execution,
                    evidence_basis=evidence_basis,
                    final_answer=final_answer,
                )
                if should_repair_failed_only:
                    simple_alternate_attempted = True
                    failed_only_risk_report = {
                        "flags": ["failed_only_repair"],
                        "severity": "low",
                        "reasons": ["Normal research runtime ended with failed, no-code, or empty evidence."],
                        "fragile_question": False,
                        "critical": False,
                    }
                    simple_prompt = _simple_alternate_code_prompt(
                        ex,
                        artifact_context,
                        expected_answer_type=expected_answer_type,
                        risk_report=failed_only_risk_report,
                    )
                    simple_alternate_raw_output = model.invoke(simple_prompt).content
                    raw_output = f"{raw_output}\n\n--- failed-only simple alternate response ---\n{simple_alternate_raw_output}"
                    llm_calls += 1
                    simple_alternate_code = (
                        _extract_json_field(simple_alternate_raw_output, "python_code")
                        or _extract_json_field(simple_alternate_raw_output, "code")
                        or extract_python_code(simple_alternate_raw_output)
                    )
                    if simple_alternate_code:
                        simple_alternate_result = run_python_code(
                            simple_alternate_code,
                            timeout_sec=min(20, cfg.max_runtime_sec_per_problem),
                            cwd=_common_cwd(ex.data_files),
                        )
                        simple_validation = normalize_data_final_answer(
                            ex.question,
                            simple_alternate_result.get("answer"),
                            expected_answer_type,
                        )
                        simple_alternate_result["answer"] = simple_validation["answer"]
                        tool_calls.append(
                            {
                                "tool": "python_failed_only_simple_repair",
                                "status": simple_alternate_result.get("status"),
                                "stdout": simple_alternate_result.get("stdout"),
                                "stderr": simple_alternate_result.get("stderr"),
                            }
                        )
                    else:
                        simple_validation = {"valid": False, "mismatch_reason": "missing_answer", "answer": None}
                        simple_alternate_result = {"status": "no_code", "answer": None, "stdout": "", "stderr": ""}
                    hypotheses.append(
                        build_hypothesis_record(
                            answer=simple_alternate_result.get("answer"),
                            source="failed_only_simple_alternate_code",
                            evidence_artifact_ids=["failed_only_simple_repair:result"],
                            verifier_status="supported"
                            if _simple_alternate_is_valid(simple_alternate_result, simple_validation)
                            else "needs_check",
                        )
                    )
                    failed_only_repair_selection = _select_failed_only_repair_answer(
                        question=ex.question,
                        expected_answer_type=expected_answer_type,
                        runtime_answer=final_answer,
                        runtime_basis=evidence_basis,
                        runtime_tier=evidence_tier,
                        selected_evidence_ids=selected_evidence_ids,
                        rejected_evidence_ids=rejected_evidence_ids,
                        simple_alternate_result=simple_alternate_result,
                    )
                    if failed_only_repair_selection["selected"]:
                        previous_answer = final_answer
                        final_answer = failed_only_repair_selection["selected_answer"]
                        evidence_basis = failed_only_repair_selection["basis"]
                        evidence_tier = "finite_support"
                        selected_evidence_ids = failed_only_repair_selection["selected_evidence_ids"]
                        rejected_evidence_ids = failed_only_repair_selection["rejected_evidence_ids"]
                        hypotheses.append(
                            build_hypothesis_record(
                                answer=previous_answer,
                                source="runtime_pre_failed_only_repair",
                                evidence_artifact_ids=[],
                                verifier_status="refuted",
                                contradiction_count=1,
                            )
                        )
                else:
                    failed_only_repair_selection = {
                        "attempted": False,
                        "selected": False,
                        "basis": "failed_only_simple_repair_abstained",
                        "reason": "runtime_evidence_not_failed",
                        "previous_answer": final_answer,
                        "selected_answer": final_answer,
                        "selected_evidence_ids": selected_evidence_ids,
                        "rejected_evidence_ids": rejected_evidence_ids,
                    }
                trace_events.append({"node_id": "data_failed_only_repair", "details": failed_only_repair_selection})
            if mode in {*PORTFOLIO_DATA_MODES, *PORTFOLIO_BEAM_DATA_MODES}:
                if compiler_selection.get("selected"):
                    compiler_answer = normalize_data_final_answer(ex.question, compiler_selection.get("answer"), expected_answer_type)["answer"]
                    hypotheses.append(
                        build_hypothesis_record(
                            answer=compiler_answer,
                            source="query_compiler",
                            evidence_artifact_ids=["compiler:selection"],
                            verifier_status="needs_check",
                            contradiction_count=0 if data_answers_equivalent(compiler_answer, final_answer) else 1,
                        )
                    )
                semantic_report = build_semantic_risk_report(
                    question=ex.question,
                    expected_answer_type=expected_answer_type,
                    primary_code=analysis_code,
                    primary_result=execution,
                    verification_code=verification_code,
                    verification_result=verification,
                    evidence_basis=evidence_basis,
                    correlated_verification_risk=correlated_verification_risk,
                    data_artifacts=artifacts,
                    enable_polarity_flag=portfolio_variant_config.negation_polarity_check,
                    enable_mean_denominator_guard=portfolio_variant_config.mean_denominator_guard,
                )
                semantic_risk_report = semantic_report.to_dict()
                if step_tools_enabled:
                    semantic_risk_report = _merge_step_validation_into_semantic_risk(
                        semantic_risk_report,
                        step_validation_report,
                    )
                should_run_portfolio_simple = should_run_simple_alternate(semantic_risk_report, evidence_basis)
                if (
                    portfolio_variant_config.negation_polarity_check
                    and "polarity_sensitive_question" in semantic_risk_report.get("flags", [])
                    and evidence_basis != "primary_and_independent_verification_agree"
                ):
                    should_run_portfolio_simple = True
                if should_run_portfolio_simple:
                    simple_alternate_attempted = True
                    simple_prompt = _simple_alternate_code_prompt(
                        ex,
                        artifact_context,
                        expected_answer_type=expected_answer_type,
                        risk_report=semantic_risk_report,
                    )
                    simple_alternate_raw_output = model.invoke(simple_prompt).content
                    raw_output = f"{raw_output}\n\n--- simple alternate response ---\n{simple_alternate_raw_output}"
                    llm_calls += 1
                    simple_alternate_code = (
                        _extract_json_field(simple_alternate_raw_output, "python_code")
                        or _extract_json_field(simple_alternate_raw_output, "code")
                        or extract_python_code(simple_alternate_raw_output)
                    )
                    if simple_alternate_code:
                        simple_alternate_result = run_python_code(
                            simple_alternate_code,
                            timeout_sec=min(20, cfg.max_runtime_sec_per_problem),
                            cwd=_common_cwd(ex.data_files),
                        )
                        simple_validation = normalize_data_final_answer(
                            ex.question,
                            simple_alternate_result.get("answer"),
                            expected_answer_type,
                        )
                        simple_alternate_result["answer"] = simple_validation["answer"]
                        tool_calls.append(
                            {
                                "tool": "python_simple_alternate",
                                "status": simple_alternate_result.get("status"),
                                "stdout": simple_alternate_result.get("stdout"),
                                "stderr": simple_alternate_result.get("stderr"),
                            }
                        )
                    else:
                        simple_validation = {"valid": False, "mismatch_reason": "missing_answer", "answer": None}
                        simple_alternate_result = {"status": "no_code", "answer": None, "stdout": "", "stderr": ""}
                    hypotheses.append(
                        build_hypothesis_record(
                            answer=simple_alternate_result.get("answer"),
                            source="simple_alternate_code",
                            evidence_artifact_ids=["simple_alternate:result"],
                            verifier_status="supported" if simple_alternate_result.get("status") == "passed" and _candidate_type_valid(simple_validation) else "needs_check",
                        )
                    )
                portfolio = _select_portfolio_answer(
                    question=ex.question,
                    expected_answer_type=expected_answer_type,
                    runtime_answer=final_answer,
                    runtime_basis=evidence_basis,
                    runtime_tier=evidence_tier,
                    selected_evidence_ids=selected_evidence_ids,
                    rejected_evidence_ids=rejected_evidence_ids,
                    compiler_selection=compiler_selection,
                    simple_alternate_result=simple_alternate_result,
                    simple_alternate_code=simple_alternate_code,
                    semantic_risk_report=semantic_risk_report,
                    portfolio_variant_config=portfolio_variant_config,
                    data_artifacts=artifacts,
                )
                if portfolio.get("overrode") and portfolio_variant_config.sql_dual_verifier:
                    sql_verifier_result = _run_sql_verifier_for_portfolio_selection(
                        selected_answer=portfolio.get("selected_answer"),
                        expected_answer_type=expected_answer_type,
                        data_files=ex.data_files,
                        compiler_candidates=compiler_candidates,
                        compiler_results=compiler_results,
                        compiler_selection=compiler_selection,
                    )
                    portfolio["sql_verifier"] = sql_verifier_result
                    if sql_verifier_result.get("agrees_with_selected"):
                        portfolio["selected_evidence_ids"] = list(
                            dict.fromkeys([*portfolio.get("selected_evidence_ids", []), "sql_verifier:selection"])
                        )
                        portfolio["reason"] = f"{portfolio.get('reason')}; sql verifier agreed with selected override"
                portfolio_selection = portfolio
                if portfolio["overrode"]:
                    previous_answer = final_answer
                    final_answer = portfolio["selected_answer"]
                    evidence_basis = portfolio["selection_basis"]
                    evidence_tier = portfolio["evidence_tier"]
                    selected_evidence_ids = portfolio["selected_evidence_ids"]
                    rejected_evidence_ids = portfolio["rejected_evidence_ids"]
                    hypotheses.append(
                        build_hypothesis_record(
                            answer=previous_answer,
                            source="runtime_pre_portfolio",
                            evidence_artifact_ids=[],
                            verifier_status="refuted",
                            contradiction_count=1,
                        )
                    )
                trace_events.append({"node_id": "data_semantic_risk_checker", "details": semantic_risk_report})
                trace_events.append({"node_id": "data_portfolio_selector", "details": portfolio_selection})
            if mode in {*BEAM_REPAIR_DATA_MODES, *PORTFOLIO_BEAM_DATA_MODES}:
                if compiler_selection.get("selected"):
                    compiler_answer = normalize_data_final_answer(ex.question, compiler_selection.get("answer"), expected_answer_type)["answer"]
                    hypotheses.append(
                        build_hypothesis_record(
                            answer=compiler_answer,
                            source="query_compiler",
                            evidence_artifact_ids=["compiler:selection"],
                            verifier_status="needs_check",
                            contradiction_count=0 if data_answers_equivalent(compiler_answer, final_answer) else 1,
                        )
                    )
                semantic_report = build_semantic_risk_report(
                    question=ex.question,
                    expected_answer_type=expected_answer_type,
                    primary_code=analysis_code,
                    primary_result=execution,
                    verification_code=verification_code,
                    verification_result=verification,
                    evidence_basis=evidence_basis,
                    correlated_verification_risk=correlated_verification_risk,
                    data_artifacts=artifacts,
                    enable_polarity_flag=True,
                    enable_mean_denominator_guard=True,
                )
                semantic_risk_report = semantic_report.to_dict()
                if step_tools_enabled:
                    semantic_risk_report = _merge_step_validation_into_semantic_risk(
                        semantic_risk_report,
                        step_validation_report,
                    )
                run_beam, beam_trigger_reason = _should_run_beam_candidates(
                    question=ex.question,
                    expected_answer_type=expected_answer_type,
                    execution=execution,
                    verification=verification,
                    evidence_basis=evidence_basis,
                    evidence_tier=evidence_tier,
                    final_answer=final_answer,
                    semantic_risk_report=semantic_risk_report,
                    compiler_selection=compiler_selection,
                    allow_fragile_clean_multisupport=portfolio_variant_config.beam_fragile_clean_multisupport,
                )
                beam_required_operation_reason = _beam_required_operation_reason(beam_trigger_reason)
                if run_beam:
                    beam_prompt = _beam_candidate_code_prompt(
                        ex,
                        artifact_context,
                        artifacts=artifacts,
                        expected_answer_type=expected_answer_type,
                        risk_report=semantic_risk_report,
                        beam_width=3,
                        step_tool_context=step_tool_context,
                    )
                    beam_raw_output = model.invoke(beam_prompt).content
                    raw_output = f"{raw_output}\n\n--- beam repair candidates response ---\n{beam_raw_output}"
                    llm_calls += 1
                    candidate_codes = _extract_beam_candidate_codes(beam_raw_output, beam_width=3)
                    for candidate in candidate_codes:
                        candidate_id = f"beam:{candidate.get('candidate_id') or len(beam_results) + 1}"
                        original_beam_code = candidate.get("python_code")
                        beam_code, schema_rewrites = _canonicalize_beam_code_columns(original_beam_code, artifacts)
                        strategy = candidate.get("strategy")
                        grounding_issues = _beam_code_schema_grounding_issues(beam_code, artifacts)
                        if grounding_issues:
                            beam_validation = {
                                "valid": False,
                                "mismatch_reason": "schema_grounding_error",
                                "answer": None,
                                "unknown_columns": grounding_issues,
                            }
                            beam_execution = {
                                "status": "schema_grounding_error",
                                "answer": None,
                                "stdout": "",
                                "stderr": f"Unknown dataframe columns: {grounding_issues}",
                                "returncode": None,
                            }
                            tool_calls.append(
                                {
                                    "tool": "python_beam_repair_candidate",
                                    "status": "schema_grounding_error",
                                    "candidate_id": candidate_id,
                                    "stderr": beam_execution["stderr"],
                                }
                            )
                        elif beam_code:
                            beam_execution = run_python_code(
                                beam_code,
                                timeout_sec=min(20, cfg.max_runtime_sec_per_problem),
                                cwd=_common_cwd(ex.data_files),
                            )
                            beam_validation = normalize_data_final_answer(
                                ex.question,
                                beam_execution.get("answer"),
                                expected_answer_type,
                            )
                            beam_execution["answer"] = beam_validation["answer"]
                            tool_calls.append(
                                {
                                    "tool": "python_beam_repair_candidate",
                                    "status": beam_execution.get("status"),
                                    "candidate_id": candidate_id,
                                    "stdout": beam_execution.get("stdout"),
                                    "stderr": beam_execution.get("stderr"),
                                }
                            )
                        else:
                            beam_validation = {"valid": False, "mismatch_reason": "missing_answer", "answer": None}
                            beam_execution = {"status": "no_code", "answer": None, "stdout": "", "stderr": ""}
                        candidate_risk = build_semantic_risk_report(
                            question=ex.question,
                            expected_answer_type=expected_answer_type,
                            primary_code=beam_code,
                            primary_result=beam_execution,
                            evidence_basis="executed_primary_code" if beam_execution.get("status") == "passed" else "llm_or_failed_code",
                            data_artifacts=artifacts,
                            enable_mean_denominator_guard=True,
                        ).to_dict()
                        required_operation_passed = (
                            _beam_candidate_has_required_operation(beam_code, beam_required_operation_reason)
                            if beam_required_operation_reason
                            else None
                        )
                        beam_step_outputs: dict[str, Any] = {}
                        beam_step_validation_report: dict[str, Any] = {}
                        if step_tools_enabled:
                            beam_step_outputs = extract_step_outputs(beam_execution.get("stdout", ""))
                            beam_step_validation_report = validate_step_outputs(
                                ex.question,
                                step_plan,
                                grounding_probe,
                                beam_code,
                                beam_execution,
                            ).to_dict()
                        beam_valid = _beam_candidate_is_valid(beam_execution, beam_validation, candidate_risk)
                        if step_tools_enabled:
                            beam_valid = beam_valid and bool(
                                beam_step_validation_report.get("step_validation_passed")
                                or not beam_step_validation_report.get("critical", True)
                            )
                        beam_result = {
                            "candidate_id": candidate_id,
                            "strategy": strategy,
                            "status": beam_execution.get("status"),
                            "answer": beam_execution.get("answer"),
                            "valid": beam_valid,
                            "validation": beam_validation,
                            "semantic_risk_report": candidate_risk,
                            "step_outputs": beam_step_outputs,
                            "step_validation_report": beam_step_validation_report,
                            "step_validation_passed": beam_step_validation_report.get("step_validation_passed"),
                            "required_operation_reason": beam_required_operation_reason,
                            "required_operation_passed": required_operation_passed,
                            "schema_grounding_rewrites": schema_rewrites,
                            "schema_grounding_issues": grounding_issues,
                            "original_code": original_beam_code,
                            "code": beam_code,
                            "stdout": beam_execution.get("stdout", ""),
                            "stderr": beam_execution.get("stderr", ""),
                            "returncode": beam_execution.get("returncode"),
                        }
                        beam_results.append(beam_result)
                        hypotheses.append(
                            build_hypothesis_record(
                                answer=beam_result.get("answer"),
                                source=f"beam_repair_candidate:{strategy or candidate_id}",
                                evidence_artifact_ids=[candidate_id],
                                verifier_status="supported" if beam_result.get("valid") else "needs_check",
                            )
                        )
                beam_selection = _select_beam_answer(
                    question=ex.question,
                    expected_answer_type=expected_answer_type,
                    runtime_answer=final_answer,
                    runtime_basis=evidence_basis,
                    runtime_tier=evidence_tier,
                    selected_evidence_ids=selected_evidence_ids,
                    rejected_evidence_ids=rejected_evidence_ids,
                    compiler_selection=compiler_selection,
                    beam_results=beam_results,
                    semantic_risk_report=semantic_risk_report,
                    attempted=run_beam,
                    trigger_reason=beam_trigger_reason,
                    allow_clean_multisupport_override=portfolio_variant_config.beam_fragile_clean_multisupport,
                    clean_multisupport_diagnostic_only=portfolio_variant_config.beam_clean_multisupport_diagnostic_only,
                )
                if beam_selection["selected"]:
                    previous_answer = final_answer
                    final_answer = beam_selection["selected_answer"]
                    evidence_basis = beam_selection["selection_basis"]
                    evidence_tier = beam_selection["evidence_tier"]
                    selected_evidence_ids = beam_selection["selected_evidence_ids"]
                    rejected_evidence_ids = beam_selection["rejected_evidence_ids"]
                    if beam_selection["overrode"]:
                        hypotheses.append(
                            build_hypothesis_record(
                                answer=previous_answer,
                                source="runtime_pre_beam_repair",
                                evidence_artifact_ids=[],
                                verifier_status="refuted",
                                contradiction_count=1,
                            )
                        )
                trace_events.append({"node_id": "data_semantic_risk_checker", "details": semantic_risk_report})
                trace_events.append(
                    {
                        "node_id": "data_beam_repair_candidate_executor",
                        "details": {
                            "attempted": run_beam,
                            "trigger_reason": beam_trigger_reason,
                            "candidate_count": len(beam_results),
                            "valid_candidate_count": sum(1 for result in beam_results if result.get("valid")),
                            "pruned_candidate_count": sum(1 for result in beam_results if not result.get("valid")),
                        },
                    }
                )
                trace_events.append({"node_id": "data_beam_repair_selector", "details": beam_selection})
            if portfolio_variant_config.multisupport_audit:
                strong_basis = evidence_basis in {
                    "primary_and_independent_verification_agree",
                    "beam_runtime_agree",
                    "beam_candidates_agree",
                    "beam_fragile_clean_multisupport_agree",
                    "compiler_and_runtime_agree",
                }
                null_correlated_basis = bool(
                    portfolio_variant_config.multisupport_audit_null_answer
                    and evidence_basis == "correlated_verification_agreement"
                    and _null_like_data_answer(final_answer)
                )
                if evidence_tier == "multi_support" or strong_basis or null_correlated_basis:
                    audit_obj = build_multisupport_audit_report(
                        question=ex.question,
                        expected_answer_type=expected_answer_type,
                        primary_code=analysis_code,
                        verification_code=verification_code,
                        final_answer=final_answer,
                        semantic_risk_report=semantic_risk_report,
                        compiler_selection=compiler_selection,
                        beam_selection=beam_selection,
                        data_artifacts=artifacts,
                        enable_null_answer_risk=portfolio_variant_config.multisupport_audit_null_answer,
                    )
                    multisupport_audit_report = audit_obj.to_dict()
                    multisupport_audit_selection = {
                        "triggered": True,
                        "demoted": False,
                        "repair_triggered": False,
                        "repair_selected": False,
                        "selected_source": "runtime",
                        "previous_answer": final_answer,
                        "selected_answer": final_answer,
                        "reason": "audit_low_risk",
                    }
                    if audit_obj.demote_multi_support and evidence_tier == "multi_support":
                        evidence_basis = "audited_multi_support_risk"
                        evidence_tier = "finite_support"
                        multisupport_audit_selection["demoted"] = True
                        multisupport_audit_selection["reason"] = "audit_demoted_multi_support"
                    if should_trigger_multisupport_repair(audit_obj):
                        multisupport_audit_selection["repair_triggered"] = True
                        if not simple_alternate_attempted:
                            simple_alternate_attempted = True
                            simple_prompt = _simple_alternate_code_prompt(
                                ex,
                                artifact_context,
                                expected_answer_type=expected_answer_type,
                                risk_report=multisupport_audit_report,
                            )
                            simple_alternate_raw_output = model.invoke(simple_prompt).content
                            raw_output = f"{raw_output}\n\n--- multisupport audit simple alternate response ---\n{simple_alternate_raw_output}"
                            llm_calls += 1
                            simple_alternate_code = (
                                _extract_json_field(simple_alternate_raw_output, "python_code")
                                or _extract_json_field(simple_alternate_raw_output, "code")
                                or extract_python_code(simple_alternate_raw_output)
                            )
                            if simple_alternate_code:
                                simple_alternate_result = run_python_code(
                                    simple_alternate_code,
                                    timeout_sec=min(20, cfg.max_runtime_sec_per_problem),
                                    cwd=_common_cwd(ex.data_files),
                                )
                                simple_validation = normalize_data_final_answer(
                                    ex.question,
                                    simple_alternate_result.get("answer"),
                                    expected_answer_type,
                                )
                                simple_alternate_result["answer"] = simple_validation["answer"]
                                tool_calls.append(
                                    {
                                        "tool": "python_multisupport_audit_simple_repair",
                                        "status": simple_alternate_result.get("status"),
                                        "stdout": simple_alternate_result.get("stdout"),
                                        "stderr": simple_alternate_result.get("stderr"),
                                    }
                                )
                            else:
                                simple_validation = {"valid": False, "mismatch_reason": "missing_answer", "answer": None}
                                simple_alternate_result = {"status": "no_code", "answer": None, "stdout": "", "stderr": ""}
                            hypotheses.append(
                                build_hypothesis_record(
                                    answer=simple_alternate_result.get("answer"),
                                    source="multisupport_audit_simple_alternate_code",
                                    evidence_artifact_ids=["multisupport_audit:simple_alternate"],
                                    verifier_status="supported"
                                    if simple_alternate_result.get("status") == "passed" and _candidate_type_valid(simple_validation)
                                    else "needs_check",
                                )
                            )
                        simple_validation = normalize_data_final_answer(
                            ex.question,
                            simple_alternate_result.get("answer"),
                            expected_answer_type,
                        )
                        simple_answer = simple_validation.get("answer")
                        simple_candidate_risk = build_semantic_risk_report(
                            question=ex.question,
                            expected_answer_type=expected_answer_type,
                            primary_code=simple_alternate_code,
                            primary_result=simple_alternate_result,
                            evidence_basis="executed_primary_code"
                            if simple_alternate_result.get("status") == "passed"
                            else "llm_or_failed_code",
                            data_artifacts=artifacts,
                            enable_polarity_flag=True,
                            enable_mean_denominator_guard=True,
                        ).to_dict()
                        compiler_validation = normalize_data_final_answer(
                            ex.question,
                            compiler_selection.get("answer"),
                            expected_answer_type,
                        )
                        compiler_valid = bool(compiler_selection.get("selected")) and _candidate_type_valid(compiler_validation)
                        compiler_agrees = bool(
                            compiler_valid
                            and simple_answer not in {None, ""}
                            and data_answers_equivalent(compiler_validation.get("answer"), simple_answer)
                        )
                        beam_agrees = any(
                            result.get("valid")
                            and simple_answer not in {None, ""}
                            and data_answers_equivalent(result.get("answer"), simple_answer)
                            for result in beam_results
                        )
                        simple_valid = _simple_alternate_is_valid(simple_alternate_result, simple_validation)
                        simple_safe = simple_valid and _scalar_like_answer(simple_answer) and not simple_candidate_risk.get("critical")
                        can_override = bool(
                            simple_safe
                            and (final_answer is not None or portfolio_variant_config.multisupport_audit_null_answer)
                            and not data_answers_equivalent(simple_answer, final_answer)
                            and (audit_obj.risk_level == "critical" or compiler_agrees or beam_agrees)
                        )
                        if can_override:
                            previous_answer = final_answer
                            previous_selected_evidence_ids = list(selected_evidence_ids)
                            final_answer = simple_answer
                            evidence_basis = "multisupport_audit_simple_repair"
                            evidence_tier = "finite_support"
                            selected_evidence_ids = ["multisupport_audit:simple_alternate"]
                            rejected_evidence_ids = list(dict.fromkeys([*rejected_evidence_ids, *previous_selected_evidence_ids]))
                            multisupport_audit_selection.update(
                                {
                                    "repair_selected": True,
                                    "selected_source": "simple_alternate",
                                    "previous_answer": previous_answer,
                                    "selected_answer": final_answer,
                                    "reason": "audit_high_risk_simple_alternate_selected",
                                    "simple_candidate_risk": simple_candidate_risk,
                                    "compiler_agrees": compiler_agrees,
                                    "beam_agrees": beam_agrees,
                                }
                            )
                            hypotheses.append(
                                build_hypothesis_record(
                                    answer=previous_answer,
                                    source="runtime_pre_multisupport_audit",
                                    evidence_artifact_ids=[],
                                    verifier_status="refuted",
                                    contradiction_count=1,
                                )
                            )
                        else:
                            multisupport_audit_selection.update(
                                {
                                    "selected_source": "runtime",
                                    "selected_answer": final_answer,
                                    "reason": "audit_repair_abstained",
                                    "simple_candidate_risk": simple_candidate_risk,
                                    "compiler_agrees": compiler_agrees,
                                    "beam_agrees": beam_agrees,
                                }
                            )
                    trace_events.append({"node_id": "data_multisupport_audit", "details": multisupport_audit_report})
                    trace_events.append({"node_id": "data_multisupport_audit_selector", "details": multisupport_audit_selection})
                else:
                    multisupport_audit_selection = {
                        "triggered": False,
                        "demoted": False,
                        "repair_triggered": False,
                        "repair_selected": False,
                        "selected_source": "runtime",
                        "previous_answer": final_answer,
                        "selected_answer": final_answer,
                        "reason": "evidence_not_strong_multisupport",
                    }
            if mode in CONSENSUS_DATA_MODES:
                semantic_report = build_semantic_risk_report(
                    question=ex.question,
                    expected_answer_type=expected_answer_type,
                    primary_code=analysis_code,
                    primary_result=execution,
                    verification_code=verification_code,
                    verification_result=verification,
                    evidence_basis=evidence_basis,
                    correlated_verification_risk=correlated_verification_risk,
                    data_artifacts=artifacts,
                )
                semantic_risk_report = semantic_report.to_dict()
                run_consensus, consensus_trigger_reason = _should_run_consensus_candidates(
                    execution=execution,
                    verification=verification,
                    evidence_basis=evidence_basis,
                    evidence_tier=evidence_tier,
                    final_answer=final_answer,
                    semantic_risk_report=semantic_risk_report,
                )
                if run_consensus:
                    for candidate_index in (1, 2):
                        consensus_prompt = _consensus_candidate_code_prompt(
                            ex,
                            artifact_context,
                            expected_answer_type=expected_answer_type,
                            risk_report=semantic_risk_report,
                            candidate_index=candidate_index,
                        )
                        consensus_raw_output = model.invoke(consensus_prompt).content
                        raw_output = f"{raw_output}\n\n--- consensus candidate {candidate_index} response ---\n{consensus_raw_output}"
                        llm_calls += 1
                        consensus_code = (
                            _extract_json_field(consensus_raw_output, "python_code")
                            or _extract_json_field(consensus_raw_output, "code")
                            or extract_python_code(consensus_raw_output)
                        )
                        if consensus_code:
                            consensus_execution = run_python_code(
                                consensus_code,
                                timeout_sec=min(20, cfg.max_runtime_sec_per_problem),
                                cwd=_common_cwd(ex.data_files),
                            )
                            consensus_validation = normalize_data_final_answer(
                                ex.question,
                                consensus_execution.get("answer"),
                                expected_answer_type,
                            )
                            consensus_execution["answer"] = consensus_validation["answer"]
                            tool_calls.append(
                                {
                                    "tool": f"python_consensus_candidate_{candidate_index}",
                                    "status": consensus_execution.get("status"),
                                    "stdout": consensus_execution.get("stdout"),
                                    "stderr": consensus_execution.get("stderr"),
                                }
                            )
                        else:
                            consensus_validation = {"valid": False, "mismatch_reason": "missing_answer", "answer": None}
                            consensus_execution = {"status": "no_code", "answer": None, "stdout": "", "stderr": ""}
                        candidate_id = f"consensus:candidate_{candidate_index}"
                        consensus_result = {
                            "candidate_id": candidate_id,
                            "candidate_index": candidate_index,
                            "status": consensus_execution.get("status"),
                            "answer": consensus_execution.get("answer"),
                            "valid": _simple_alternate_is_valid(consensus_execution, consensus_validation),
                            "validation": consensus_validation,
                            "code": consensus_code,
                            "stdout": consensus_execution.get("stdout", ""),
                            "stderr": consensus_execution.get("stderr", ""),
                            "returncode": consensus_execution.get("returncode"),
                        }
                        consensus_results.append(consensus_result)
                        hypotheses.append(
                            build_hypothesis_record(
                                answer=consensus_result.get("answer"),
                                source=f"consensus_candidate_{candidate_index}_code",
                                evidence_artifact_ids=[candidate_id],
                                verifier_status="supported" if consensus_result.get("valid") else "needs_check",
                            )
                        )
                consensus_selection = _select_consensus_answer(
                    question=ex.question,
                    expected_answer_type=expected_answer_type,
                    runtime_answer=final_answer,
                    runtime_basis=evidence_basis,
                    runtime_tier=evidence_tier,
                    selected_evidence_ids=selected_evidence_ids,
                    rejected_evidence_ids=rejected_evidence_ids,
                    consensus_results=consensus_results,
                    semantic_risk_report=semantic_risk_report,
                    attempted=run_consensus,
                    trigger_reason=consensus_trigger_reason,
                )
                if consensus_selection["selected"]:
                    previous_answer = final_answer
                    final_answer = consensus_selection["selected_answer"]
                    evidence_basis = consensus_selection["selection_basis"]
                    evidence_tier = consensus_selection["evidence_tier"]
                    selected_evidence_ids = consensus_selection["selected_evidence_ids"]
                    rejected_evidence_ids = consensus_selection["rejected_evidence_ids"]
                    if consensus_selection["overrode"]:
                        hypotheses.append(
                            build_hypothesis_record(
                                answer=previous_answer,
                                source="runtime_pre_consensus",
                                evidence_artifact_ids=[],
                                verifier_status="refuted",
                                contradiction_count=1,
                            )
                        )
                trace_events.append({"node_id": "data_semantic_risk_checker", "details": semantic_risk_report})
                trace_events.append(
                    {
                        "node_id": "data_consensus_candidate_executor",
                        "details": {
                            "attempted": run_consensus,
                            "trigger_reason": consensus_trigger_reason,
                            "candidate_count": len(consensus_results),
                            "valid_candidate_count": sum(1 for result in consensus_results if result.get("valid")),
                        },
                    }
                )
                trace_events.append({"node_id": "data_consensus_selector", "details": consensus_selection})
            ledger_artifact = build_hypothesis_ledger_artifact(hypotheses)
            selection_artifact = build_evidence_selection_artifact(
                selected_answer=final_answer,
                selected_evidence_ids=selected_evidence_ids,
                rejected_evidence_ids=rejected_evidence_ids,
                basis=evidence_basis,
                evidence_tier=evidence_tier,
            )
            research_artifacts.extend([ledger_artifact, selection_artifact])
            artifacts.extend([ledger_artifact, selection_artifact])
            trace_events.append({"node_id": "data_hypothesis_ledger", "details": ledger_artifact})
            trace_events.append({"node_id": "data_evidence_selector", "details": selection_artifact})
        trace_events.append({"node_id": "data_code_executor", "details": {"status": execution.get("status"), "answer": final_answer}})
    else:
        raise ValueError(mode)

    scoring = score_data_prediction(final_answer, ex.target)
    evidence_supported = evidence_tier in {"finite_support", "multi_support"} and final_answer is not None
    passed_checks = _passed_data_checks(execution, verification, independent_verification_passed)
    failed_checks = _failed_data_checks(execution, verification, mode, evidence_basis)
    if playbook_selection.get("selected_playbook_ids") and playbook_obligation_report.get("passed"):
        passed_checks.append("playbook_obligations")
    if playbook_selection.get("selected_playbook_ids") and not playbook_obligation_report.get("passed", True):
        failed_checks.append("playbook_obligation_failed")
    evidence_report = {
        "candidate_id": "data_candidate_1",
        "tier": evidence_tier,
        "evidence_score": 0.9 if evidence_tier == "multi_support" else (0.65 if evidence_tier == "finite_support" else 0.0),
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
        "supporting_artifact_ids": selected_evidence_ids,
        "contradicting_artifact_ids": rejected_evidence_ids,
        "summary": _evidence_summary(evidence_basis),
    }
    return {
        "run_id": str(uuid4()),
        "problem_id": ex.id,
        "question": ex.question,
        "problem": ex.question,
        "target_answer": ex.target,
        "expected_answer_type": expected_answer_type,
        "answer_type_mismatch": evidence_basis == "answer_type_mismatch",
        "mode": mode,
        "model_name": cfg.model_name,
        "data_files": [str(path) for path in ex.data_files],
        "data_artifacts": artifacts,
        "research_artifacts": research_artifacts,
        "data_artifact_context": artifact_context,
        "compiler_candidates": compiler_candidates,
        "compiler_results": compiler_results,
        "compiler_selection": compiler_selection,
        "expert_card_context": expert_card_context,
        "expert_card_retrieval": expert_card_retrieval,
        "task_type_report": task_type_report,
        "playbook_selection": playbook_selection,
        "playbook_context": playbook_context,
        "playbook_obligation_report": playbook_obligation_report,
        "playbook_obligation_passed": bool(playbook_obligation_report.get("passed", True)),
        "playbook_repair_triggered": playbook_repair_triggered,
        "grounding_probe": grounding_probe,
        "grounding_probe_context": grounding_probe_context,
        "step_plan": step_plan,
        "step_plan_context": step_plan_context,
        "step_outputs": step_outputs,
        "step_validation_report": step_validation_report,
        "analysis_plan": analysis_plan,
        "analysis_code": analysis_code,
        "verification_code": verification_code,
        "repair_code": repair_code,
        "repair_attempted": repair_attempted,
        "repair_success": repair_success,
        "simple_alternate_code": simple_alternate_code,
        "simple_alternate_attempted": simple_alternate_attempted,
        "simple_alternate_result": simple_alternate_result,
        "simple_alternate_raw_output": simple_alternate_raw_output,
        "semantic_risk_report": semantic_risk_report,
        "portfolio_selection": portfolio_selection,
        "portfolio_variant_config": portfolio_variant_config.to_dict(),
        "sql_verifier_result": sql_verifier_result,
        "consensus_results": consensus_results,
        "consensus_selection": consensus_selection,
        "beam_results": beam_results,
        "beam_selection": beam_selection,
        "multisupport_audit_report": multisupport_audit_report,
        "multisupport_audit_selection": multisupport_audit_selection,
        "failed_only_repair_selection": failed_only_repair_selection,
        "execution_result": execution,
        "verification_result": verification,
        "repair_raw_output": repair_raw_output,
        "raw_output": raw_output,
        "final_answer": final_answer,
        "normalized_prediction": normalize_answer(final_answer),
        "normalized_target": normalize_answer(ex.target),
        "is_correct": bool(scoring["is_correct"]),
        "is_verified": evidence_supported,
        "scoring": scoring,
        "evidence_reports": [evidence_report],
        "hypothesis_ledger": hypotheses,
        "selected_evidence_ids": selected_evidence_ids,
        "rejected_evidence_ids": rejected_evidence_ids,
        "evidence_selection_basis": evidence_basis,
        "evidence_tier": evidence_tier,
        "independent_verification_passed": independent_verification_passed,
        "correlated_verification_risk": correlated_verification_risk,
        "trace_events": trace_events,
        "llm_calls": llm_calls,
        "tool_calls": tool_calls,
        "latency_sec": time.perf_counter() - started,
    }


def prediction_from_data_state(state: dict[str, Any]) -> dict[str, Any]:
    scoring = state.get("scoring") or score_data_prediction(state.get("final_answer"), state.get("target_answer"))
    execution = state.get("execution_result") or {}
    verification = state.get("verification_result") or {}
    research_artifacts = state.get("research_artifacts", [])
    hypotheses = state.get("hypothesis_ledger", [])
    compiler_candidates = state.get("compiler_candidates", [])
    compiler_results = state.get("compiler_results", [])
    compiler_selection = state.get("compiler_selection", {})
    semantic_risk_report = state.get("semantic_risk_report") or {}
    simple_alternate_result = state.get("simple_alternate_result") or {}
    portfolio_selection = state.get("portfolio_selection") or {}
    portfolio_variant_config = state.get("portfolio_variant_config") or {"variant_id": "none", "enabled_features": []}
    sql_verifier_result = state.get("sql_verifier_result") or {}
    consensus_results = state.get("consensus_results") or []
    consensus_selection = state.get("consensus_selection") or {}
    beam_results = state.get("beam_results") or []
    beam_selection = state.get("beam_selection") or {}
    beam_rewritten_results = [result for result in beam_results if result.get("schema_grounding_rewrites")]
    multisupport_audit_report = state.get("multisupport_audit_report") or {}
    multisupport_audit_selection = state.get("multisupport_audit_selection") or {}
    failed_only_repair_selection = state.get("failed_only_repair_selection") or {}
    playbook_selection = state.get("playbook_selection") or {}
    playbook_obligation_report = state.get("playbook_obligation_report") or {}
    grounding_probe = state.get("grounding_probe") or {}
    grounding_probe_warnings = grounding_probe.get("warnings", [])
    step_plan = state.get("step_plan") or {}
    step_outputs = state.get("step_outputs") or {}
    step_validation_report = state.get("step_validation_report") or {}
    compiler_answer = compiler_selection.get("answer")
    compiler_agrees_with_llm = (
        data_answers_equivalent(compiler_answer, state.get("final_answer"))
        if compiler_answer is not None and state.get("final_answer") is not None and state.get("mode") != "data_query_compiler_only"
        else None
    )
    return {
        "run_id": state.get("run_id"),
        "problem_id": state.get("problem_id"),
        "mode": state.get("mode"),
        "question": state.get("question"),
        "expected_answer_type": state.get("expected_answer_type"),
        "answer_type_mismatch": bool(state.get("answer_type_mismatch")),
        "data_files": state.get("data_files", []),
        "raw_model_output": state.get("raw_output"),
        "analysis_code": state.get("analysis_code"),
        "verification_code": state.get("verification_code"),
        "repair_code": state.get("repair_code"),
        "repair_attempted": bool(state.get("repair_attempted")),
        "repair_success": bool(state.get("repair_success")),
        "simple_alternate_code": state.get("simple_alternate_code"),
        "simple_alternate_attempted": bool(state.get("simple_alternate_attempted")),
        "simple_alternate_result": simple_alternate_result,
        "simple_alternate_answer": simple_alternate_result.get("answer"),
        "simple_alternate_execution_passed": simple_alternate_result.get("status") == "passed",
        "semantic_risk_report": semantic_risk_report,
        "semantic_risk_flags": semantic_risk_report.get("flags", []),
        "semantic_risk_severity": semantic_risk_report.get("severity", "none"),
        "portfolio_selection": portfolio_selection,
        "portfolio_selected_source": portfolio_selection.get("selected_source", "runtime"),
        "portfolio_overrode": bool(portfolio_selection.get("overrode")),
        "portfolio_override_reason": portfolio_selection.get("reason"),
        "portfolio_candidate_count": portfolio_selection.get("candidate_count", 0),
        "portfolio_variant_id": portfolio_variant_config.get("variant_id", "none"),
        "portfolio_variant_features": portfolio_variant_config.get("enabled_features", []),
        "portfolio_variant_selected": bool(portfolio_selection.get("overrode")),
        "portfolio_variant_abstained_reason": portfolio_selection.get("abstained_reason") or (None if portfolio_selection.get("overrode") else portfolio_selection.get("reason")),
        "portfolio_variant_guard_flags": portfolio_selection.get("guard_flags", []),
        "portfolio_variant_noop_override": str(portfolio_selection.get("reason", "")).startswith("candidate_equivalent_to_runtime"),
        "sql_verifier_attempted": bool(sql_verifier_result.get("attempted")),
        "sql_verifier_status": sql_verifier_result.get("status"),
        "sql_verifier_answer": sql_verifier_result.get("answer"),
        "sql_verifier_agrees_with_selected": sql_verifier_result.get("agrees_with_selected"),
        "sql_verifier_result": sql_verifier_result,
        "consensus_results": consensus_results,
        "consensus_attempted": bool(consensus_selection.get("attempted")),
        "consensus_selected": bool(consensus_selection.get("selected")),
        "consensus_overrode": bool(consensus_selection.get("overrode")),
        "consensus_selected_source": consensus_selection.get("selected_source", "runtime"),
        "consensus_selection_basis": consensus_selection.get("selection_basis"),
        "consensus_reason": consensus_selection.get("reason"),
        "consensus_trigger_reason": consensus_selection.get("trigger_reason"),
        "consensus_previous_answer": consensus_selection.get("previous_answer"),
        "consensus_selected_answer": consensus_selection.get("selected_answer"),
        "consensus_candidate_count": len(consensus_results),
        "consensus_valid_candidate_count": sum(1 for result in consensus_results if result.get("valid")),
        "consensus_execution_success_count": sum(1 for result in consensus_results if result.get("status") == "passed"),
        "consensus_agreement_count": consensus_selection.get("agreement_count", 0),
        "consensus_candidate_answers": [result.get("answer") for result in consensus_results],
        "beam_results": beam_results,
        "beam_attempted": bool(beam_selection.get("attempted")),
        "beam_selected": bool(beam_selection.get("selected")),
        "beam_overrode": bool(beam_selection.get("overrode")),
        "beam_selected_source": beam_selection.get("selected_source", "runtime"),
        "beam_selection_basis": beam_selection.get("selection_basis"),
        "beam_reason": beam_selection.get("reason"),
        "beam_trigger_reason": beam_selection.get("trigger_reason"),
        "beam_previous_answer": beam_selection.get("previous_answer"),
        "beam_selected_answer": beam_selection.get("selected_answer"),
        "beam_candidate_count": len(beam_results),
        "beam_valid_candidate_count": sum(1 for result in beam_results if result.get("valid")),
        "beam_execution_success_count": sum(1 for result in beam_results if result.get("status") == "passed"),
        "beam_schema_grounding_error_count": sum(
            1
            for result in beam_results
            if result.get("status") == "schema_grounding_error" or result.get("schema_grounding_issues")
        ),
        "beam_schema_rewrite_count": sum(len(result.get("schema_grounding_rewrites") or []) for result in beam_results),
        "beam_schema_rewrite_candidate_count": len(beam_rewritten_results),
        "beam_schema_rewrite_execution_success_count": sum(
            1 for result in beam_rewritten_results if result.get("status") == "passed"
        ),
        "beam_schema_rewrite_valid_count": sum(1 for result in beam_rewritten_results if result.get("valid")),
        "beam_answer_group_count": beam_selection.get("answer_group_count", 0),
        "beam_winning_group_size": beam_selection.get("winning_group_size", 0),
        "beam_required_operation_reason": beam_selection.get("required_operation_reason"),
        "beam_required_operation_pass_count": sum(1 for result in beam_results if result.get("required_operation_passed") is True),
        "beam_fragile_clean_multisupport_attempted": str(beam_selection.get("trigger_reason") or "").startswith(
            "fragile_clean_multi_support:"
        ),
        "beam_fragile_clean_multisupport_selected": beam_selection.get("selection_basis")
        == "beam_fragile_clean_multisupport_agree",
        "beam_pruned_count": len([result for result in beam_results if not result.get("valid")]),
        "beam_pruned_candidate_ids": beam_selection.get("pruned_candidate_ids", []),
        "beam_candidate_answers": [result.get("answer") for result in beam_results],
        "multisupport_audit_report": multisupport_audit_report,
        "multisupport_audit_applicable": bool(multisupport_audit_report.get("applicable")),
        "multisupport_audit_flags": multisupport_audit_report.get("flags", []),
        "multisupport_audit_risk_level": multisupport_audit_report.get("risk_level", "none"),
        "multisupport_demoted": bool(multisupport_audit_selection.get("demoted")),
        "multisupport_repair_triggered": bool(multisupport_audit_selection.get("repair_triggered")),
        "multisupport_repair_selected": bool(multisupport_audit_selection.get("repair_selected")),
        "multisupport_selected_source": multisupport_audit_selection.get("selected_source", "runtime"),
        "multisupport_previous_answer": multisupport_audit_selection.get("previous_answer"),
        "multisupport_selected_answer": multisupport_audit_selection.get("selected_answer"),
        "multisupport_audit_selection": multisupport_audit_selection,
        "failed_only_repair_selection": failed_only_repair_selection,
        "failed_only_repair_attempted": bool(failed_only_repair_selection.get("attempted")),
        "failed_only_repair_selected": bool(failed_only_repair_selection.get("selected")),
        "failed_only_repair_basis": failed_only_repair_selection.get("basis"),
        "failed_only_repair_reason": failed_only_repair_selection.get("reason"),
        "failed_only_previous_answer": failed_only_repair_selection.get("previous_answer"),
        "failed_only_selected_answer": failed_only_repair_selection.get("selected_answer"),
        "correlated_verification_risk": bool(state.get("correlated_verification_risk")),
        "execution_result": execution,
        "verification_result": verification,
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
        "verification_execution_status": verification.get("status"),
        "verification_execution_passed": verification.get("status") == "passed",
        "independent_verification_passed": bool(state.get("independent_verification_passed")),
        "data_artifact_count": len(state.get("data_artifacts", [])),
        "data_artifact_types": [artifact.get("artifact_type") for artifact in state.get("data_artifacts", [])],
        "research_artifact_count": len(research_artifacts),
        "research_artifact_types": [artifact.get("artifact_type") for artifact in research_artifacts],
        "analysis_plan_present": bool(state.get("analysis_plan")),
        "compiler_candidate_count": len(compiler_candidates),
        "compiler_selected": bool(compiler_selection.get("selected")),
        "compiler_selection_basis": compiler_selection.get("basis"),
        "compiler_intents": [candidate.get("intent") for candidate in compiler_candidates],
        "compiler_grounding_confidence": compiler_selection.get("confidence", 0.0),
        "compiler_execution_success_count": sum(1 for result in compiler_results if result.get("status") == "passed"),
        "compiler_answer": compiler_answer,
        "compiler_agrees_with_llm": compiler_agrees_with_llm,
        "compiler_artifact_count": sum(1 for artifact in research_artifacts if str(artifact.get("artifact_type", "")).startswith("Compiler")),
        "compiler_candidates": compiler_candidates,
        "compiler_results": compiler_results,
        "compiler_selection": compiler_selection,
        "expert_card_control": (state.get("expert_card_retrieval") or {}).get("control", "none"),
        "expert_card_ids": [card.get("card_id") for card in (state.get("expert_card_retrieval") or {}).get("cards", [])],
        "expert_card_count": len((state.get("expert_card_retrieval") or {}).get("cards", [])),
        "expert_context_chars": len(state.get("expert_card_context") or ""),
        "expert_card_reason": (state.get("expert_card_retrieval") or {}).get("reason"),
        "task_type_report": state.get("task_type_report") or {},
        "selected_playbook_ids": playbook_selection.get("selected_playbook_ids", []),
        "playbook_control": playbook_selection.get("control", "none"),
        "playbook_reason": playbook_selection.get("reason"),
        "playbook_context_chars": len(state.get("playbook_context") or ""),
        "playbook_obligation_report": playbook_obligation_report,
        "playbook_obligation_passed": bool(playbook_obligation_report.get("passed", True)),
        "playbook_repair_triggered": bool(state.get("playbook_repair_triggered")),
        "grounding_probe": grounding_probe,
        "grounding_probe_context_chars": len(state.get("grounding_probe_context") or ""),
        "resolved_column_count": len(grounding_probe.get("resolved_columns", [])),
        "resolved_value_count": len(grounding_probe.get("resolved_values", [])),
        "candidate_filter_count": len(grounding_probe.get("candidate_filters", [])),
        "zero_row_filter_warning_count": sum(1 for warning in grounding_probe_warnings if warning.get("type") == "zero_row_filter"),
        "step_plan": step_plan,
        "step_outputs": step_outputs,
        "step_outputs_present": bool(step_validation_report.get("step_outputs_present")),
        "step_validation_report": step_validation_report,
        "step_validation_passed": bool(step_validation_report.get("step_validation_passed", True)) if step_plan else False,
        "step_validation_failed_steps": step_validation_report.get("failed_steps", []),
        "step_required_operation_passed": bool(step_validation_report.get("required_operation_passed", True)) if step_plan else False,
        "hypothesis_count": len(hypotheses),
        "verified_hypothesis_count": sum(1 for item in hypotheses if item.get("verifier_status") == "verified"),
        "verification_artifact_count": sum(1 for artifact in research_artifacts if artifact.get("artifact_type") == "VerificationArtifact"),
        "evidence_selection_basis": state.get("evidence_selection_basis"),
        "selected_evidence_ids": state.get("selected_evidence_ids", []),
        "rejected_evidence_ids": state.get("rejected_evidence_ids", []),
        "evidence_tier": state.get("evidence_tier"),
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


def _bare_data_prompt(ex: DataAnalysisExample) -> str:
    files = "\n".join(f"- {path.name}" for path in ex.data_files)
    return f"""Question:
{ex.question}

Available CSV files:
{files}

Answer:"""


def _raw_with_data_prompt(ex: DataAnalysisExample, artifact_context: str) -> str:
    return f"""Question:
{ex.question}

{artifact_context}

Answer:"""


def _step_tool_prompt_context(grounding_probe_context: str, step_plan_context: str) -> str:
    if not grounding_probe_context and not step_plan_context:
        return ""
    return f"""
STEP TOOLS CONTRACT
The following target-free artifacts are procedural constraints, not evidence. Use them to ground code.
Your Python code must import json and emit this line before the final answer:
print("STEP_OUTPUTS_JSON:", json.dumps(step_outputs, default=str))
Where step_outputs is a dict with keys:
- grounded_columns: exact CSV columns used
- grounded_values: categorical/date/time values used or [] if none
- filter_row_count: integer row count after the main filter, or None
- operation_used: short string such as nunique, isna, mean, groupby_rank, boolean_exists, scalar_lookup
- intermediate_shape: shape/count/value before scalarization
- final_answer: the same scalar printed as Final answer

{grounding_probe_context}

{step_plan_context}
"""


def _simple_alternate_code_prompt(
    ex: DataAnalysisExample,
    artifact_context: str,
    *,
    expected_answer_type: str,
    risk_report: dict[str, Any],
) -> str:
    files = "\n".join(f"- {path.name}: {path}" for path in ex.data_files)
    boolean_instruction = "For yes/no questions, print exactly Final answer: True or Final answer: False." if expected_answer_type == "boolean" else ""
    return f"""Write one simple alternate pandas script for a semantically risky data-analysis answer.
Return a single Python code block only. Do not return JSON.
The code must print exactly one line: Final answer: <answer>
{boolean_instruction}
Do not use any target answer, outside knowledge, benchmark metadata, or previous final answer.
Prefer direct pandas operations over clever abstractions.
Before categorical filters, inspect actual values and use case-insensitive matching when needed.
For mean/average questions, skip missing values by default; do not fill missing values with zero unless the question explicitly says to.
For midnight, use timestamp/hour value 0 unless the data itself proves a different convention.
Do not add extra filters that are not explicitly requested by the question.

Question:
{ex.question}

Expected answer type: {expected_answer_type}

Semantic risk flags:
{json.dumps(risk_report.get("flags", []), ensure_ascii=False)}

CSV files:
{files}

{artifact_context}
"""


def _consensus_candidate_code_prompt(
    ex: DataAnalysisExample,
    artifact_context: str,
    *,
    expected_answer_type: str,
    risk_report: dict[str, Any],
    candidate_index: int,
) -> str:
    files = "\n".join(f"- {path.name}: {path}" for path in ex.data_files)
    boolean_instruction = "For yes/no questions, print exactly Final answer: True or Final answer: False." if expected_answer_type == "boolean" else ""
    if candidate_index == 1:
        strategy = (
            "Use the most direct pandas expression possible. Ground columns and values from the schema/sample values, "
            "then compute exactly the requested scalar."
        )
    else:
        strategy = (
            "Use an independent formulation from candidate 1: prefer explicit masks, intermediate sanity variables, "
            "and a different aggregation expression when possible."
        )
    return f"""Write consensus candidate {candidate_index} for a data-analysis question.
Return a single Python code block only. Do not return JSON.
The code must print exactly one line: Final answer: <answer>
{boolean_instruction}
Do not use any target answer, outside knowledge, benchmark metadata, previous final answer, or task id.
Do not print intermediate rows, lists, labels, or explanations as the final answer.
{strategy}

Rules:
- For categorical filters, inspect actual values and use robust matching only for the requested value.
- For mean/average, skip missing values by default; do not fill missing values with zero unless explicitly requested.
- For top/most/least questions, aggregate first, then sort by the aggregate value.
- For midnight, use timestamp/hour value 0 unless the data itself proves a different convention.
- Do not add filters that are not explicitly requested by the question.

Question:
{ex.question}

Expected answer type: {expected_answer_type}

Semantic risk flags:
{json.dumps(risk_report.get("flags", []), ensure_ascii=False)}

CSV files:
{files}

{artifact_context}
"""


def _beam_schema_grounding_contract(artifacts: list[dict[str, Any]], *, max_chars: int = 1800) -> str:
    """Build a compact target-free schema contract for executable beam candidates."""
    stats_by_file = {
        artifact.get("file_name"): artifact.get("stats", {})
        for artifact in artifacts
        if artifact.get("artifact_type") == "ColumnStatsArtifact"
    }
    sections = ["SCHEMA GROUNDING CONTRACT"]
    for artifact in artifacts:
        if artifact.get("artifact_type") != "DatasetSchemaArtifact":
            continue
        file_name = artifact.get("file_name")
        columns = [str(column) for column in artifact.get("columns", [])]
        dtypes = artifact.get("dtypes", {})
        stats = stats_by_file.get(file_name, {})
        sections.append(f"- File {file_name}:")
        sections.append("  Exact columns, copy verbatim:")
        sections.append("  " + ", ".join(f"`{column}`" for column in columns))
        column_hints: list[str] = []
        for column in columns:
            dtype = dtypes.get(column)
            stat = stats.get(column, {}) if isinstance(stats, dict) else {}
            if stat.get("type") == "categorical":
                examples = stat.get("examples", [])[:5]
                if examples:
                    column_hints.append(f"`{column}` categorical examples={examples}")
                else:
                    column_hints.append(f"`{column}` dtype={dtype}")
            elif stat.get("type") == "numeric":
                column_hints.append(
                    f"`{column}` numeric min={stat.get('min')} max={stat.get('max')} missing={stat.get('missing')}"
                )
            else:
                column_hints.append(f"`{column}` dtype={dtype}")
        if column_hints:
            sections.append("  Column hints:")
            sections.append("  " + "; ".join(column_hints))
    sections.append("Grounding rule: any df[...] column reference not copied from these exact columns is invalid.")
    text = "\n".join(sections)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 80].rstrip() + "\n... [schema grounding contract truncated]"


def _beam_candidate_code_prompt(
    ex: DataAnalysisExample,
    artifact_context: str,
    *,
    artifacts: list[dict[str, Any]],
    expected_answer_type: str,
    risk_report: dict[str, Any],
    beam_width: int,
    step_tool_context: str = "",
) -> str:
    files = "\n".join(f"- {path.name}: {path}" for path in ex.data_files)
    boolean_instruction = "For yes/no questions, every candidate must print exactly Final answer: True or Final answer: False." if expected_answer_type == "boolean" else ""
    schema_contract = _beam_schema_grounding_contract(artifacts)
    return f"""Generate {beam_width} independent pandas candidate scripts for a risky data-analysis question.
Return strict JSON only, with this shape:
{{"candidates":[{{"candidate_id":"beam_1","strategy":"direct_filter_or_aggregate","python_code":"..."}}, ...]}}
Each python_code must print exactly one line: Final answer: <answer>
{boolean_instruction}

Hard rules:
- Do not use any target answer, outside knowledge, benchmark metadata, task id, or previous final answer.
- Make candidates genuinely different: vary grounding, masks, aggregation, or sanity-check formulation.
- Prefer executable, short pandas code over explanations.
- Do not print intermediate rows, lists, labels, or explanations as the final answer.
- Treat column names as case-sensitive. Copy exact column names from SCHEMA GROUNDING CONTRACT only.
- Do not invent snake_case/lowercase synonyms for columns. If no exact column grounding exists, emit a safe candidate that prints no answer.
- If filtering a categorical value, inspect the observed examples first and match against values that actually appear.
- For categorical filters, inspect actual values and use robust matching only for the requested value.
- For mean/average, skip missing values by default; do not fill missing values with zero unless explicitly requested.
- For top/most/least questions, aggregate first, then sort by the aggregate value.
- For negated or any/all questions, compute the boolean condition directly.
- For midnight, use timestamp/hour value 0 unless the data itself proves a different convention.
- Do not add filters that are not explicitly requested by the question.

Question:
{ex.question}

Expected answer type: {expected_answer_type}

Semantic risk flags:
{json.dumps(risk_report.get("flags", []), ensure_ascii=False)}

CSV files:
{files}

{schema_contract}

{step_tool_context}

{artifact_context}
"""


def _code_prompt(
    ex: DataAnalysisExample,
    artifact_context: str,
    include_skills: bool,
    *,
    expert_card_context: str = "",
    playbook_context: str = "",
    step_tool_context: str = "",
) -> str:
    files = "\n".join(f"- {path.name}: {path}" for path in ex.data_files)
    skills = f"\n{_compact_data_skill_context()}\n" if include_skills else ""
    verification_instruction = (
        "Return a single Python code block only. Do not return JSON. The runtime will ask for independent verification separately."
        if include_skills
        else 'Return either strict JSON with key "python_code" or a single Python code block.'
    )
    return f"""You are a careful data-analysis agent. Write Python code to answer the question using the CSV files.
{verification_instruction}
The code must print exactly one line: Final answer: <answer>
For yes/no questions, print Final answer: True or Final answer: False.
For yes/no questions, verify the boolean condition directly; do not print an intermediate name, city, row, or label.
Do not use the walrus operator. Use simple assignment statements for compatibility.
If a column dtype is bool, compare it to True or False, not to strings like 'True' or 'False'.
Use pandas if helpful. Do not fabricate data.

Question:
{ex.question}

CSV files:
{files}

{artifact_context}
{step_tool_context}
{skills}
{playbook_context}
{expert_card_context}
"""


def _verification_code_prompt(
    ex: DataAnalysisExample,
    artifact_context: str,
    *,
    analysis_code: str | None,
    execution: dict[str, Any],
    expert_card_context: str = "",
    playbook_context: str = "",
    step_tool_context: str = "",
) -> str:
    files = "\n".join(f"- {path.name}: {path}" for path in ex.data_files)
    primary_status = execution.get("status")
    primary_stderr = (execution.get("stderr") or "")[-1200:]
    return f"""You are verifying a data-analysis answer with an independent pandas query.
Write a NEW Python script that recomputes the answer using a different expression when possible.
Return a single Python code block only. Do not return JSON.
The code must print exactly one line: Final answer: <answer>
For yes/no questions, print Final answer: True or Final answer: False.
For yes/no questions, verify the boolean condition directly; do not print an intermediate name, city, row, or label.
Do not use the walrus operator. Use simple assignment statements for compatibility.
If a column dtype is bool, compare it to True or False, not to strings like 'True' or 'False'.
Do not use any target answer or outside knowledge.

Question:
{ex.question}

CSV files:
{files}

Primary execution status: {primary_status}
Primary stderr:
{primary_stderr}

Primary code:
```python
{analysis_code or ''}
```

{artifact_context}
{step_tool_context}
{playbook_context}
{expert_card_context}
"""


def _should_repair_primary(execution: dict[str, Any], primary_validation: dict[str, Any]) -> bool:
    status = execution.get("status")
    if status in {"failed", "timeout", "no_code"}:
        return True
    return primary_validation.get("mismatch_reason") == "answer_type_mismatch"


def _should_run_failed_only_repair(*, execution: dict[str, Any], evidence_basis: str, final_answer: Any) -> bool:
    status = execution.get("status")
    if evidence_basis == "llm_or_failed_code":
        return True
    if status in {"failed", "timeout", "no_code"}:
        return True
    return final_answer in {None, ""}


def _select_failed_only_repair_answer(
    *,
    question: str,
    expected_answer_type: str,
    runtime_answer: str | None,
    runtime_basis: str,
    runtime_tier: str,
    selected_evidence_ids: list[str],
    rejected_evidence_ids: list[str],
    simple_alternate_result: dict[str, Any],
) -> dict[str, Any]:
    simple_validation = normalize_data_final_answer(question, simple_alternate_result.get("answer"), expected_answer_type)
    selected_ids = list(selected_evidence_ids)
    rejected_ids = list(rejected_evidence_ids)

    def abstain(reason: str) -> dict[str, Any]:
        return {
            "attempted": True,
            "selected": False,
            "basis": "failed_only_simple_repair_abstained",
            "reason": reason,
            "previous_answer": runtime_answer,
            "selected_answer": runtime_answer,
            "runtime_basis": runtime_basis,
            "runtime_tier": runtime_tier,
            "simple_status": simple_alternate_result.get("status"),
            "simple_answer": simple_alternate_result.get("answer"),
            "selected_evidence_ids": selected_ids,
            "rejected_evidence_ids": rejected_ids,
        }

    if not _simple_alternate_is_valid(simple_alternate_result, simple_validation):
        return abstain(simple_validation.get("mismatch_reason") or simple_alternate_result.get("status") or "invalid_simple_alternate")

    simple_answer = simple_validation["answer"]
    if not _scalar_like_answer(simple_answer):
        return abstain("non_scalar_simple_alternate")
    if not _should_run_failed_only_repair(execution={"status": "not_run"}, evidence_basis=runtime_basis, final_answer=runtime_answer):
        return abstain("runtime_evidence_not_failed")

    rejected = list(dict.fromkeys([*rejected_ids, *selected_ids]))
    return {
        "attempted": True,
        "selected": True,
        "basis": "failed_only_simple_repair",
        "reason": "runtime evidence failed or empty and simple alternate produced a valid scalar answer",
        "previous_answer": runtime_answer,
        "selected_answer": simple_answer,
        "runtime_basis": runtime_basis,
        "runtime_tier": runtime_tier,
        "simple_status": simple_alternate_result.get("status"),
        "simple_answer": simple_answer,
        "selected_evidence_ids": ["failed_only_simple_repair:result"],
        "rejected_evidence_ids": rejected,
    }


def _simple_alternate_is_valid(simple_alternate_result: dict[str, Any], validation: dict[str, Any]) -> bool:
    return (
        simple_alternate_result.get("status") == "passed"
        and _candidate_type_valid(validation)
        and validation.get("answer") not in {None, ""}
    )


def _scalar_like_answer(answer: Any) -> bool:
    if answer in {None, ""}:
        return False
    if isinstance(answer, (list, tuple, dict, set)):
        return False
    text = str(answer).strip()
    if not text:
        return False
    if "\n" in text:
        return False
    if len(text) > 300:
        return False
    if text.startswith("[") and text.endswith("]"):
        try:
            parsed = ast.literal_eval(text)
        except Exception:
            return False
        return not isinstance(parsed, (list, tuple, dict, set)) or len(parsed) == 1
    return True


def _null_like_data_answer(answer: Any) -> bool:
    if answer is None:
        return True
    text = str(answer).strip().lower()
    return text in {"", "none", "nan", "null", "na", "n/a", "<na>", "[]", "{}"}


def _repair_code_prompt(
    ex: DataAnalysisExample,
    artifact_context: str,
    *,
    analysis_code: str | None,
    execution: dict[str, Any],
    expected_answer_type: str,
    expert_card_context: str = "",
    playbook_context: str = "",
    playbook_obligation_report: dict[str, Any] | None = None,
    step_tool_context: str = "",
) -> str:
    files = "\n".join(f"- {path.name}: {path}" for path in ex.data_files)
    status = execution.get("status")
    stdout = (execution.get("stdout") or "")[-1200:]
    stderr = (execution.get("stderr") or "")[-1600:]
    type_instruction = "For yes/no questions, print exactly Final answer: True or Final answer: False." if expected_answer_type == "boolean" else ""
    failed_obligations = (playbook_obligation_report or {}).get("failed_obligations", [])
    repair_hints = (playbook_obligation_report or {}).get("repair_hints", [])
    obligation_context = ""
    if failed_obligations or repair_hints:
        obligation_context = (
            "\nFailed playbook obligations:\n"
            f"{json.dumps(failed_obligations, ensure_ascii=False)}\n"
            "Repair hints:\n"
            f"{json.dumps(repair_hints, ensure_ascii=False)}\n"
        )
    return f"""Repair the failed data-analysis Python code.
Write a corrected pandas script. Return one Python code block only.
The code must print exactly one line: Final answer: <answer>
{type_instruction}
Do not use any target answer, outside knowledge, or benchmark metadata.
Do not return an intermediate row, city, label, or list when the question asks for a boolean or scalar.

Question:
{ex.question}

Expected answer type: {expected_answer_type}

CSV files:
{files}

Previous execution status: {status}
Previous stdout:
{stdout}

Previous stderr:
{stderr}

Previous code:
```python
{analysis_code or ''}
```

{artifact_context}
{step_tool_context}
{playbook_context}
{obligation_context}
{expert_card_context}
"""


def _should_run_consensus_candidates(
    *,
    execution: dict[str, Any],
    verification: dict[str, Any],
    evidence_basis: str,
    evidence_tier: str,
    final_answer: str | None,
    semantic_risk_report: dict[str, Any],
) -> tuple[bool, str]:
    if evidence_basis == "primary_and_independent_verification_agree" and evidence_tier == "multi_support" and not semantic_risk_report.get("critical"):
        return False, "clean_multi_support"
    if evidence_basis in {"llm_or_failed_code", "answer_type_mismatch", "correlated_verification_agreement", "independent_verification_override"}:
        return True, f"risky_evidence_basis:{evidence_basis}"
    if execution.get("status") in {"failed", "timeout", "no_code"}:
        return True, f"primary_execution_{execution.get('status')}"
    if verification.get("status") in {"failed", "timeout", "no_code"} and evidence_basis == "executed_primary_code":
        return True, f"verification_{verification.get('status')}_with_primary_only"
    if final_answer in {None, ""}:
        return True, "missing_final_answer"
    if semantic_risk_report.get("critical"):
        return True, "critical_semantic_risk"
    if semantic_risk_report.get("fragile_question") and evidence_basis == "executed_primary_code":
        return True, "fragile_primary_only"
    return False, "no_consensus_trigger"


def _select_consensus_answer(
    *,
    question: str,
    expected_answer_type: str,
    runtime_answer: str | None,
    runtime_basis: str,
    runtime_tier: str,
    selected_evidence_ids: list[str],
    rejected_evidence_ids: list[str],
    consensus_results: list[dict[str, Any]],
    semantic_risk_report: dict[str, Any],
    attempted: bool,
    trigger_reason: str,
) -> dict[str, Any]:
    valid_results = [
        result
        for result in consensus_results
        if result.get("valid") and _scalar_like_answer(result.get("answer"))
    ]
    groups = _group_consensus_results(valid_results)
    best_group = max(groups, key=lambda group: len(group), default=[])
    agreement_count = len(best_group)
    critical = bool(semantic_risk_report.get("critical"))
    risky_basis = runtime_basis in {
        "llm_or_failed_code",
        "answer_type_mismatch",
        "correlated_verification_agreement",
        "independent_verification_override",
        "executed_primary_code",
    }

    def keep(reason: str) -> dict[str, Any]:
        return {
            "attempted": attempted,
            "selected": False,
            "overrode": False,
            "selected_source": "runtime",
            "reason": reason,
            "trigger_reason": trigger_reason,
            "candidate_count": len(consensus_results),
            "valid_candidate_count": len(valid_results),
            "agreement_count": agreement_count,
            "previous_answer": runtime_answer,
            "selected_answer": runtime_answer,
            "runtime_basis": runtime_basis,
            "runtime_tier": runtime_tier,
            "selection_basis": runtime_basis,
            "evidence_tier": runtime_tier,
            "selected_evidence_ids": selected_evidence_ids,
            "rejected_evidence_ids": rejected_evidence_ids,
        }

    if not attempted:
        return keep("consensus_not_triggered")
    if not valid_results:
        return keep("no_valid_consensus_candidates")

    runtime_clean_multi = runtime_basis == "primary_and_independent_verification_agree" and runtime_tier == "multi_support" and not critical
    if runtime_clean_multi:
        return keep("clean_runtime_multi_support")

    consensus_answer = best_group[0].get("answer") if best_group else None
    consensus_ids = [str(result.get("candidate_id")) for result in best_group if result.get("candidate_id")]
    if agreement_count >= 2 and consensus_answer not in {None, ""}:
        if runtime_answer is not None and data_answers_equivalent(consensus_answer, runtime_answer):
            return {
                "attempted": attempted,
                "selected": True,
                "overrode": False,
                "selected_source": "runtime_consensus_agree",
                "reason": "consensus candidates agreed with runtime answer",
                "trigger_reason": trigger_reason,
                "candidate_count": len(consensus_results),
                "valid_candidate_count": len(valid_results),
                "agreement_count": agreement_count,
                "previous_answer": runtime_answer,
                "selected_answer": runtime_answer,
                "runtime_basis": runtime_basis,
                "runtime_tier": runtime_tier,
                "selection_basis": "consensus_runtime_agree",
                "evidence_tier": "multi_support" if runtime_tier in {"finite_support", "multi_support"} else "finite_support",
                "selected_evidence_ids": list(dict.fromkeys([*selected_evidence_ids, *consensus_ids])),
                "rejected_evidence_ids": rejected_evidence_ids,
            }
        if risky_basis or critical:
            return {
                "attempted": attempted,
                "selected": True,
                "overrode": True,
                "selected_source": "consensus_candidates",
                "reason": "at least two type-valid consensus candidates agreed against risky runtime evidence",
                "trigger_reason": trigger_reason,
                "candidate_count": len(consensus_results),
                "valid_candidate_count": len(valid_results),
                "agreement_count": agreement_count,
                "previous_answer": runtime_answer,
                "selected_answer": consensus_answer,
                "runtime_basis": runtime_basis,
                "runtime_tier": runtime_tier,
                "selection_basis": "consensus_candidates_agree",
                "evidence_tier": "multi_support",
                "selected_evidence_ids": consensus_ids,
                "rejected_evidence_ids": list(dict.fromkeys([*rejected_evidence_ids, *selected_evidence_ids])),
            }

    if runtime_basis in {"llm_or_failed_code", "answer_type_mismatch"} and len(valid_results) == 1:
        only = valid_results[0]
        answer = only.get("answer")
        if answer not in {None, ""} and not (runtime_answer is not None and data_answers_equivalent(answer, runtime_answer)):
            return {
                "attempted": attempted,
                "selected": True,
                "overrode": True,
                "selected_source": "single_consensus_candidate",
                "reason": "runtime had no reliable type-valid evidence and one consensus candidate executed cleanly",
                "trigger_reason": trigger_reason,
                "candidate_count": len(consensus_results),
                "valid_candidate_count": len(valid_results),
                "agreement_count": 1,
                "previous_answer": runtime_answer,
                "selected_answer": answer,
                "runtime_basis": runtime_basis,
                "runtime_tier": runtime_tier,
                "selection_basis": "consensus_single_valid_failed_runtime",
                "evidence_tier": "finite_support",
                "selected_evidence_ids": [str(only.get("candidate_id"))],
                "rejected_evidence_ids": list(dict.fromkeys([*rejected_evidence_ids, *selected_evidence_ids])),
            }

    return keep("no_conservative_consensus_rule_matched")


def _merge_step_validation_into_semantic_risk(
    semantic_risk_report: dict[str, Any],
    step_validation_report: dict[str, Any],
) -> dict[str, Any]:
    if not step_validation_report or step_validation_report.get("step_validation_passed", True):
        return semantic_risk_report
    merged = dict(semantic_risk_report)
    flags = list(merged.get("flags", []))
    reasons = list(merged.get("reasons", []))

    def add(flag: str, reason: str) -> None:
        if flag not in flags:
            flags.append(flag)
            reasons.append(reason)

    add("step_validation_failed", "Step validator found a failed deterministic analysis step.")
    for warning in step_validation_report.get("warnings", []):
        warning_type = str(warning.get("type") or "")
        if warning_type in {"operation_mismatch", "zero_row_filter", "ungrounded_value"}:
            add(warning_type, f"Step validator warning: {warning_type}.")
    if not step_validation_report.get("required_operation_passed", True):
        add("operation_mismatch", "Code did not contain the required operation for the detected task type.")
    merged["flags"] = flags
    merged["reasons"] = reasons
    merged["fragile_question"] = True
    if step_validation_report.get("critical"):
        merged["critical"] = True
        merged["severity"] = "critical"
    elif merged.get("severity") == "none":
        merged["severity"] = "medium"
    return merged


def _should_run_beam_candidates(
    *,
    question: str = "",
    expected_answer_type: str | None = None,
    execution: dict[str, Any],
    verification: dict[str, Any],
    evidence_basis: str,
    evidence_tier: str,
    final_answer: str | None,
    semantic_risk_report: dict[str, Any],
    compiler_selection: dict[str, Any],
    allow_fragile_clean_multisupport: bool = False,
) -> tuple[bool, str]:
    if evidence_basis.startswith("portfolio_") and evidence_tier in {"finite_support", "multi_support"}:
        return False, "portfolio_selected_evidence"
    if evidence_basis == "primary_and_independent_verification_agree" and evidence_tier == "multi_support" and not semantic_risk_report.get("critical"):
        if allow_fragile_clean_multisupport:
            fragile_reason = _fragile_clean_multisupport_reason(question, expected_answer_type)
            if fragile_reason:
                return True, f"fragile_clean_multi_support:{fragile_reason}"
        return False, "clean_multi_support"
    if evidence_basis in {"llm_or_failed_code", "answer_type_mismatch", "correlated_verification_agreement"}:
        return True, f"risky_evidence_basis:{evidence_basis}"
    if execution.get("status") in {"failed", "timeout", "no_code"}:
        return True, f"primary_execution_{execution.get('status')}"
    if verification.get("status") in {"failed", "timeout", "no_code"} and evidence_basis == "executed_primary_code":
        return True, f"verification_{verification.get('status')}_with_primary_only"
    if final_answer in {None, ""}:
        return True, "missing_final_answer"
    if semantic_risk_report.get("critical"):
        return True, "critical_semantic_risk"
    if semantic_risk_report.get("fragile_question") and evidence_basis in {"executed_primary_code", "independent_verification_override"}:
        return True, "fragile_weak_runtime_evidence"
    compiler_answer = compiler_selection.get("answer")
    if compiler_selection.get("selected") and final_answer is not None and not data_answers_equivalent(compiler_answer, final_answer):
        if evidence_basis in {"executed_primary_code", "independent_verification_override", "correlated_verification_agreement"}:
            return True, "compiler_runtime_disagreement"
    return False, "no_beam_trigger"


def _fragile_clean_multisupport_reason(question: str, expected_answer_type: str | None = None) -> str | None:
    text = f" {question.lower()} "
    text = re.sub(r"\s+", " ", text)
    if expected_answer_type == "boolean" and re.search(r"\b(no|not|without|never)\b|there are no|there is no", text):
        return "negated_boolean"
    if re.search(r"\b(unique|distinct|different)\b", text):
        return "unique_count"
    if re.search(r"\b(missing|null|nan|valid|invalid)\b|not specified|without specified|unspecified", text):
        return "missingness"
    if re.search(r"\b(mean|average|avg)\b", text):
        return "mean"
    if re.search(r"\b(most common|least common|most frequent|least frequent|mode)\b", text):
        return "rank_common"
    if re.search(r"\b(worst possible|best|highest|lowest|largest|smallest|maximum|minimum|max|min)\b", text):
        return "rank_extreme"
    if re.search(r"\b(greater than|less than|more than|fewer than|at least|at most|under|over)\b|[<>]=?", text):
        return "threshold"
    return None


def _beam_required_operation_reason(trigger_reason: str | None) -> str | None:
    prefix = "fragile_clean_multi_support:"
    if not trigger_reason or not str(trigger_reason).startswith(prefix):
        return None
    return str(trigger_reason)[len(prefix) :] or None


def _beam_candidate_has_required_operation(code: str | None, required_reason: str | None) -> bool:
    if not required_reason:
        return True
    normalized = (code or "").lower()
    if required_reason == "unique_count":
        return any(token in normalized for token in ("nunique", "drop_duplicates", ".unique("))
    if required_reason == "missingness":
        return any(token in normalized for token in ("isna", "isnull", "notna", "notnull"))
    if required_reason in {"rank_common", "rank_extreme"}:
        return any(
            token in normalized
            for token in ("value_counts", "groupby", "idxmax", "idxmin", "sort_values", "nlargest", "nsmallest")
        )
    if required_reason == "mean":
        return ".mean(" in normalized or " mean(" in normalized
    if required_reason == "threshold":
        has_comparison = bool(re.search(r"(?<![<>=!])(?:>=|<=|>|<)(?![<>=])", normalized))
        has_boolean_reduction = any(token in normalized for token in (".any(", ".all(", ".sum(", "len(", ".shape[0]", ".count("))
        return has_comparison and has_boolean_reduction
    if required_reason == "negated_boolean":
        return any(token in normalized for token in ("==", "!=", ">", "<", ".any(", ".all(", ".empty", "len("))
    return True


def _beam_code_schema_grounding_issues(code: str | None, artifacts: list[dict[str, Any]]) -> list[str]:
    """Return unknown dataframe columns referenced by generated beam code.

    This is a target-free guard: it only compares candidate code against observed CSV
    schema artifacts before executing the code.
    """
    if not code:
        return []
    allowed_columns = _artifact_allowed_columns(artifacts)
    if not allowed_columns:
        return []
    dataframe_vars = _dataframe_variable_names(code)
    referenced_columns = _referenced_dataframe_columns(code, dataframe_vars)
    unknown = sorted({column for column in referenced_columns if column not in allowed_columns})
    return unknown


def _canonicalize_beam_code_columns(code: str | None, artifacts: list[dict[str, Any]]) -> tuple[str | None, list[dict[str, str]]]:
    """Rewrite unique human-readable column aliases to exact CSV headers.

    DataBench headers often include type suffixes such as `Overall<gx:number>`.
    Small models naturally emit `Overall`. This is not target leakage; it is
    target-free schema canonicalization against observed CSV headers.
    """
    if not code:
        return code, []
    alias_map = _artifact_column_aliases(artifacts)
    if not alias_map:
        return code, []
    dataframe_vars = _beam_alias_rewrite_variable_names(code)
    referenced = _referenced_dataframe_columns(code, dataframe_vars)
    replacements = {
        column: alias_map[column]
        for column in referenced
        if column in alias_map and alias_map[column] != column
    }
    if not replacements:
        return code, []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        rewritten = code
        for alias, exact in replacements.items():
            rewritten = _regex_replace_column_alias(rewritten, alias, exact, dataframe_vars)
        return rewritten, _schema_rewrite_records(replacements)
    rewriter = _BeamColumnAliasRewriter(dataframe_vars, replacements)
    rewritten_tree = rewriter.visit(tree)
    ast.fix_missing_locations(rewritten_tree)
    if not rewriter.rewrites:
        return code, []
    return ast.unparse(rewritten_tree), _schema_rewrite_records(rewriter.rewrites)


def _artifact_column_aliases(artifacts: list[dict[str, Any]]) -> dict[str, str]:
    alias_to_exact: dict[str, set[str]] = {}
    for exact in _artifact_allowed_columns(artifacts):
        aliases = {exact}
        if "<gx:" in exact and exact.endswith(">"):
            aliases.add(exact.split("<gx:", 1)[0])
        aliases.add(exact.strip())
        for alias in aliases:
            if alias:
                alias_to_exact.setdefault(alias, set()).add(exact)
    return {
        alias: next(iter(exacts))
        for alias, exacts in alias_to_exact.items()
        if len(exacts) == 1
    }


def _schema_rewrite_records(rewrites: dict[str, str]) -> list[dict[str, str]]:
    return [
        {"from": alias, "to": exact}
        for alias, exact in sorted(rewrites.items())
    ]


class _BeamColumnAliasRewriter(ast.NodeTransformer):
    def __init__(self, dataframe_vars: set[str], replacements: dict[str, str]) -> None:
        self.dataframe_vars = dataframe_vars
        self.replacements = replacements
        self.rewrites: dict[str, str] = {}

    def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
        self.generic_visit(node)
        if _dataframe_root_name(node.value) in self.dataframe_vars:
            node.slice = self._rewrite_column_literal_node(node.slice)
        return node

    def visit_Call(self, node: ast.Call) -> ast.AST:
        self.generic_visit(node)
        if not isinstance(node.func, ast.Attribute):
            return node
        if _dataframe_root_name(node.func.value) not in self.dataframe_vars:
            return node
        method = node.func.attr
        if method in {
            "groupby",
            "sort_values",
            "drop_duplicates",
            "duplicated",
            "set_index",
            "pivot_table",
            "merge",
            "join",
        } and node.args:
            node.args[0] = self._rewrite_column_literal_node(node.args[0])
        if method in {"nlargest", "nsmallest"} and len(node.args) >= 2:
            node.args[1] = self._rewrite_column_literal_node(node.args[1])
        for keyword in node.keywords:
            if keyword.arg in {"by", "subset", "columns", "on", "left_on", "right_on", "index"}:
                keyword.value = self._rewrite_column_literal_node(keyword.value)
        return node

    def _rewrite_column_literal_node(self, node: ast.AST) -> ast.AST:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            replacement = self.replacements.get(node.value)
            if replacement:
                self.rewrites[node.value] = replacement
                return ast.copy_location(ast.Constant(value=replacement), node)
            return node
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            node.elts = [self._rewrite_column_literal_node(item) for item in node.elts]
            return node
        if isinstance(node, ast.Slice):
            if node.lower:
                node.lower = self._rewrite_column_literal_node(node.lower)
            if node.upper:
                node.upper = self._rewrite_column_literal_node(node.upper)
            if node.step:
                node.step = self._rewrite_column_literal_node(node.step)
            return node
        return node


def _regex_replace_column_alias(code: str, alias: str, exact: str, dataframe_vars: set[str]) -> str:
    rewritten = code
    for name in dataframe_vars:
        direct = rf"(\b{re.escape(name)}\s*\[\s*)(['\"]){re.escape(alias)}\2(\s*\])"
        rewritten = re.sub(direct, lambda m: f"{m.group(1)}{m.group(2)}{exact}{m.group(2)}{m.group(3)}", rewritten)
    return rewritten


def _artifact_allowed_columns(artifacts: list[dict[str, Any]]) -> set[str]:
    columns: set[str] = set()
    for artifact in artifacts:
        if artifact.get("artifact_type") == "DatasetSchemaArtifact":
            columns.update(str(column) for column in artifact.get("columns", []))
    return columns


def _dataframe_variable_names(code: str) -> set[str]:
    dataframe_vars = {"df"}
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return dataframe_vars
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not _looks_like_read_csv_call(node.value):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name):
                dataframe_vars.add(target.id)
    return dataframe_vars


def _beam_alias_rewrite_variable_names(code: str) -> set[str]:
    """Return dataframe-like names for alias rewriting.

    The schema guard is intentionally conservative, but alias rewriting can be
    broader: generated beam code often filters the original frame into names
    such as `calc_df`, `subset`, or `france_data` and then uses human-readable
    column aliases on those derived frames.
    """
    dataframe_vars = set(_dataframe_variable_names(code))
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return dataframe_vars

    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            if not _expr_returns_dataframe_like(node.value, dataframe_vars):
                continue
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id not in dataframe_vars:
                    dataframe_vars.add(target.id)
                    changed = True
    return dataframe_vars


def _expr_returns_dataframe_like(node: ast.AST, dataframe_vars: set[str]) -> bool:
    if isinstance(node, ast.Name):
        return node.id in dataframe_vars
    if isinstance(node, ast.Subscript):
        return _dataframe_root_name(node.value) in dataframe_vars
    if isinstance(node, ast.IfExp):
        return _expr_returns_dataframe_like(node.body, dataframe_vars) or _expr_returns_dataframe_like(node.orelse, dataframe_vars)
    if isinstance(node, ast.Call):
        if _looks_like_read_csv_call(node) or _looks_like_pandas_dataframe_constructor(node):
            return True
        if isinstance(node.func, ast.Attribute):
            method = node.func.attr
            dataframe_methods = {
                "copy",
                "drop",
                "drop_duplicates",
                "dropna",
                "fillna",
                "groupby",
                "head",
                "merge",
                "nlargest",
                "nsmallest",
                "query",
                "reset_index",
                "sort_index",
                "sort_values",
                "tail",
                "to_frame",
            }
            return method in dataframe_methods and _dataframe_root_name(node.func.value) in dataframe_vars
    return False


def _looks_like_pandas_dataframe_constructor(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return isinstance(func, ast.Attribute) and func.attr == "DataFrame"


def _looks_like_read_csv_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr == "read_csv"
    if isinstance(func, ast.Name):
        return func.id == "read_csv"
    return False


def _referenced_dataframe_columns(code: str, dataframe_vars: set[str]) -> set[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set(_regex_dataframe_columns(code, dataframe_vars))
    columns: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript):
            if _dataframe_root_name(node.value) not in dataframe_vars:
                continue
            columns.update(_literal_column_collection(node.slice))
        elif isinstance(node, ast.Call):
            columns.update(_dataframe_method_column_references(node, dataframe_vars))
    columns.update(_regex_dataframe_columns(code, dataframe_vars))
    return columns


def _literal_subscript_string(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Str):  # pragma: no cover - py<3.8 compatibility shape
        return node.s
    return None


def _regex_dataframe_columns(code: str, dataframe_vars: set[str]) -> set[str]:
    columns: set[str] = set()
    for name in dataframe_vars:
        pattern = rf"\b{re.escape(name)}\s*\[\s*(['\"])(.*?)\1\s*\]"
        columns.update(match.group(2) for match in re.finditer(pattern, code or ""))
    return columns


def _dataframe_method_column_references(node: ast.Call, dataframe_vars: set[str]) -> set[str]:
    if not isinstance(node.func, ast.Attribute):
        return set()
    method = node.func.attr
    if _dataframe_root_name(node.func.value) not in dataframe_vars:
        return set()
    columns: set[str] = set()
    first_arg_column_methods = {
        "groupby",
        "sort_values",
        "drop_duplicates",
        "duplicated",
        "set_index",
        "pivot_table",
        "merge",
        "join",
    }
    second_arg_column_methods = {"nlargest", "nsmallest"}
    if method in first_arg_column_methods and node.args:
        columns.update(_literal_column_collection(node.args[0]))
    if method in second_arg_column_methods and len(node.args) >= 2:
        columns.update(_literal_column_collection(node.args[1]))
    for keyword in node.keywords:
        if keyword.arg in {"by", "subset", "columns", "on", "left_on", "right_on", "index"}:
            columns.update(_literal_column_collection(keyword.value))
    return columns


def _dataframe_root_name(node: ast.AST) -> str | None:
    current = node
    while isinstance(current, (ast.Attribute, ast.Call, ast.Subscript)):
        if isinstance(current, ast.Attribute):
            current = current.value
        elif isinstance(current, ast.Call):
            current = current.func
        elif isinstance(current, ast.Subscript):
            current = current.value
    return current.id if isinstance(current, ast.Name) else None


def _literal_column_collection(node: ast.AST) -> set[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return {node.value}
    if isinstance(node, ast.Str):  # pragma: no cover - py<3.8 compatibility shape
        return {node.s}
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        values: set[str] = set()
        for item in node.elts:
            values.update(_literal_column_collection(item))
        return values
    return set()


def _beam_candidate_is_valid(
    execution: dict[str, Any],
    validation: dict[str, Any],
    semantic_risk_report: dict[str, Any],
) -> bool:
    return (
        _simple_alternate_is_valid(execution, validation)
        and _scalar_like_answer(validation.get("answer"))
        and not bool(semantic_risk_report.get("critical"))
    )


def _select_beam_answer(
    *,
    question: str,
    expected_answer_type: str,
    runtime_answer: str | None,
    runtime_basis: str,
    runtime_tier: str,
    selected_evidence_ids: list[str],
    rejected_evidence_ids: list[str],
    compiler_selection: dict[str, Any],
    beam_results: list[dict[str, Any]],
    semantic_risk_report: dict[str, Any],
    attempted: bool,
    trigger_reason: str,
    allow_clean_multisupport_override: bool = False,
    clean_multisupport_diagnostic_only: bool = False,
) -> dict[str, Any]:
    required_operation_reason = _beam_required_operation_reason(trigger_reason)
    valid_results = [
        result
        for result in beam_results
        if result.get("valid") and _scalar_like_answer(result.get("answer"))
    ]
    fragile_clean_trigger = bool(required_operation_reason)
    if fragile_clean_trigger:
        selectable_results = [
            result for result in valid_results if result.get("required_operation_passed") is True
        ]
    else:
        selectable_results = valid_results
    groups = _group_consensus_results(selectable_results)
    best_group = max(groups, key=lambda group: len(group), default=[])
    winning_group_size = len(best_group)
    best_answer = best_group[0].get("answer") if best_group else None
    best_ids = [str(result.get("candidate_id")) for result in best_group if result.get("candidate_id")]
    critical = bool(semantic_risk_report.get("critical"))
    runtime_clean_multi = runtime_basis == "primary_and_independent_verification_agree" and runtime_tier == "multi_support" and not critical
    risky_basis = runtime_basis in {
        "llm_or_failed_code",
        "answer_type_mismatch",
        "correlated_verification_agreement",
        "independent_verification_override",
        "executed_primary_code",
    }
    compiler_validation = normalize_data_final_answer(question, compiler_selection.get("answer"), expected_answer_type)
    compiler_valid = bool(compiler_selection.get("selected")) and _candidate_type_valid(compiler_validation)
    compiler_answer = compiler_validation["answer"] if compiler_valid else None
    compiler_agreeing_ids = [
        str(result.get("candidate_id"))
        for result in valid_results
        if compiler_answer is not None and data_answers_equivalent(result.get("answer"), compiler_answer)
    ]
    pruned_ids = [str(result.get("candidate_id")) for result in beam_results if not result.get("valid")]

    def keep(reason: str) -> dict[str, Any]:
        return {
            "attempted": attempted,
            "selected": False,
            "overrode": False,
            "selected_source": "runtime",
            "reason": reason,
            "trigger_reason": trigger_reason,
            "candidate_count": len(beam_results),
            "valid_candidate_count": len(valid_results),
            "answer_group_count": len(groups),
            "winning_group_size": winning_group_size,
            "previous_answer": runtime_answer,
            "selected_answer": runtime_answer,
            "runtime_basis": runtime_basis,
            "runtime_tier": runtime_tier,
            "selection_basis": runtime_basis,
            "evidence_tier": runtime_tier,
            "selected_evidence_ids": selected_evidence_ids,
            "rejected_evidence_ids": rejected_evidence_ids,
            "pruned_candidate_ids": pruned_ids,
            "required_operation_reason": required_operation_reason,
            "required_operation_pass_count": sum(1 for result in beam_results if result.get("required_operation_passed") is True),
        }

    def choose(
        *,
        answer: Any,
        source: str,
        basis: str,
        tier: str,
        evidence_ids: list[str],
        reason: str,
        overrode: bool,
    ) -> dict[str, Any]:
        if overrode and runtime_answer is not None and data_answers_equivalent(answer, runtime_answer):
            overrode = False
            source = "runtime_beam_agree"
            basis = "beam_runtime_agree"
            reason = f"beam candidate agrees with runtime; {reason}"
        rejected = rejected_evidence_ids if not overrode else list(dict.fromkeys([*rejected_evidence_ids, *selected_evidence_ids]))
        return {
            "attempted": attempted,
            "selected": True,
            "overrode": overrode,
            "selected_source": source,
            "reason": reason,
            "trigger_reason": trigger_reason,
            "candidate_count": len(beam_results),
            "valid_candidate_count": len(valid_results),
            "answer_group_count": len(groups),
            "winning_group_size": winning_group_size,
            "previous_answer": runtime_answer,
            "selected_answer": answer,
            "runtime_basis": runtime_basis,
            "runtime_tier": runtime_tier,
            "selection_basis": basis,
            "evidence_tier": tier,
            "selected_evidence_ids": list(dict.fromkeys(evidence_ids)),
            "rejected_evidence_ids": rejected,
            "pruned_candidate_ids": pruned_ids,
            "required_operation_reason": required_operation_reason,
            "required_operation_pass_count": sum(1 for result in beam_results if result.get("required_operation_passed") is True),
        }

    if not attempted:
        return keep("beam_not_triggered")
    if runtime_clean_multi:
        if not (allow_clean_multisupport_override and fragile_clean_trigger):
            return keep("clean_runtime_multi_support")
        if required_operation_reason == "negated_boolean":
            return keep("fragile_clean_multisupport_negated_boolean_diagnostic_only")
        if clean_multisupport_diagnostic_only:
            if not selectable_results:
                return keep("no_valid_beam_candidates")
            if (
                winning_group_size >= 2
                and best_answer not in {None, ""}
                and runtime_answer is not None
                and data_answers_equivalent(best_answer, runtime_answer)
            ):
                return choose(
                    answer=runtime_answer,
                    source="runtime_beam_agree",
                    basis="beam_runtime_agree",
                    tier="multi_support",
                    evidence_ids=[*selected_evidence_ids, *best_ids],
                    reason="beam candidates agree with clean runtime multi-support evidence",
                    overrode=False,
                )
            return keep("fragile_clean_multisupport_diagnostic_only")
    if not selectable_results:
        return keep("no_valid_beam_candidates")

    if winning_group_size >= 2 and best_answer not in {None, ""}:
        if runtime_answer is not None and data_answers_equivalent(best_answer, runtime_answer):
            return choose(
                answer=runtime_answer,
                source="runtime_beam_agree",
                basis="beam_runtime_agree",
                tier="multi_support" if runtime_tier in {"finite_support", "multi_support"} else "finite_support",
                evidence_ids=[*selected_evidence_ids, *best_ids],
                reason="at least two beam candidates agree with runtime answer",
                overrode=False,
            )
        if runtime_clean_multi and allow_clean_multisupport_override and fragile_clean_trigger:
            return choose(
                answer=best_answer,
                source="beam_fragile_clean_multisupport",
                basis="beam_fragile_clean_multisupport_agree",
                tier="multi_support",
                evidence_ids=best_ids,
                reason=(
                    "at least two type-valid beam candidates with required operation agree against "
                    f"fragile clean multi-support runtime evidence: {required_operation_reason}"
                ),
                overrode=True,
            )
        if risky_basis or critical:
            return choose(
                answer=best_answer,
                source="beam_candidates",
                basis="beam_candidates_agree",
                tier="multi_support",
                evidence_ids=best_ids,
                reason="at least two type-valid low-risk beam candidates agree against risky runtime evidence",
                overrode=True,
            )

    if compiler_answer not in {None, ""} and compiler_agreeing_ids and (risky_basis or critical):
        if runtime_answer is None or not data_answers_equivalent(compiler_answer, runtime_answer):
            return choose(
                answer=compiler_answer,
                source="beam_compiler_agree",
                basis="beam_compiler_agreement",
                tier="multi_support" if len(compiler_agreeing_ids) >= 2 else "finite_support",
                evidence_ids=[*compiler_agreeing_ids, "compiler:selection"],
                reason="compiler and at least one low-risk beam candidate agree against risky runtime evidence",
                overrode=True,
            )

    if runtime_basis in {"llm_or_failed_code", "answer_type_mismatch"} and len(valid_results) == 1:
        only = valid_results[0]
        answer = only.get("answer")
        if answer not in {None, ""} and (runtime_answer is None or not data_answers_equivalent(answer, runtime_answer)):
            return choose(
                answer=answer,
                source="single_beam_candidate",
                basis="beam_single_valid_failed_runtime",
                tier="finite_support",
                evidence_ids=[str(only.get("candidate_id"))],
                reason="runtime had failed or wrong-type evidence and one low-risk beam candidate executed cleanly",
                overrode=True,
            )

    return keep("no_conservative_beam_rule_matched")


def _group_consensus_results(results: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    groups: list[list[dict[str, Any]]] = []
    for result in results:
        answer = result.get("answer")
        placed = False
        for group in groups:
            if data_answers_equivalent(answer, group[0].get("answer")):
                group.append(result)
                placed = True
                break
        if not placed:
            groups.append([result])
    return groups


def _select_portfolio_answer(
    *,
    question: str,
    expected_answer_type: str,
    runtime_answer: str | None,
    runtime_basis: str,
    runtime_tier: str,
    selected_evidence_ids: list[str],
    rejected_evidence_ids: list[str],
    compiler_selection: dict[str, Any],
    simple_alternate_result: dict[str, Any],
    semantic_risk_report: dict[str, Any],
    simple_alternate_code: str | None = None,
    portfolio_variant_config: PortfolioVariantConfig | None = None,
    data_artifacts: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    portfolio_variant_config = portfolio_variant_config or PortfolioVariantConfig("portfolio_v2")
    flags = set(semantic_risk_report.get("flags", []))
    critical = bool(semantic_risk_report.get("critical"))
    guard_flags: list[str] = []
    candidate_count = 1
    compiler_validation = normalize_data_final_answer(question, compiler_selection.get("answer"), expected_answer_type)
    compiler_valid = bool(compiler_selection.get("selected")) and _candidate_type_valid(compiler_validation)
    compiler_answer = compiler_validation["answer"] if compiler_valid else None
    if compiler_selection.get("selected"):
        candidate_count += 1
    simple_validation = normalize_data_final_answer(question, simple_alternate_result.get("answer"), expected_answer_type)
    simple_valid = simple_alternate_result.get("status") == "passed" and _candidate_type_valid(simple_validation)
    simple_answer = simple_validation["answer"] if simple_valid else None
    if simple_alternate_result.get("status") not in {None, "not_run", "no_code"}:
        candidate_count += 1

    def keep(reason: str) -> dict[str, Any]:
        return {
            "selected_source": "runtime",
            "overrode": False,
            "reason": reason,
            "abstained_reason": reason,
            "candidate_count": candidate_count,
            "previous_answer": runtime_answer,
            "selected_answer": runtime_answer,
            "selection_basis": runtime_basis,
            "evidence_tier": runtime_tier,
            "selected_evidence_ids": selected_evidence_ids,
            "rejected_evidence_ids": rejected_evidence_ids,
            "variant_id": portfolio_variant_config.variant_id,
            "variant_features": portfolio_variant_config.enabled_features,
            "guard_flags": guard_flags,
        }

    def choose(source: str, answer: str | None, basis: str, tier: str, evidence_id: str, reason: str) -> dict[str, Any]:
        if not _portfolio_material_change(runtime_answer, answer, flags):
            return keep(f"candidate_equivalent_to_runtime:{reason}")
        rejected = list(dict.fromkeys([*rejected_evidence_ids, *selected_evidence_ids]))
        selected = [evidence_id]
        if source == "compiler_simple_agree":
            selected = ["compiler:selection", "simple_alternate:result"]
        return {
            "selected_source": source,
            "overrode": True,
            "reason": reason,
            "abstained_reason": None,
            "candidate_count": candidate_count,
            "previous_answer": runtime_answer,
            "selected_answer": answer,
            "selection_basis": basis,
            "evidence_tier": tier,
            "selected_evidence_ids": selected,
            "rejected_evidence_ids": rejected,
            "variant_id": portfolio_variant_config.variant_id,
            "variant_features": portfolio_variant_config.enabled_features,
            "guard_flags": guard_flags,
        }

    def compiler_vetoes_simple_alternate() -> bool:
        return (
            portfolio_variant_config.compiler_veto_simple_alternate
            and compiler_valid
            and simple_valid
            and compiler_answer not in {None, ""}
            and runtime_answer not in {None, ""}
            and simple_answer not in {None, ""}
            and data_answers_equivalent(compiler_answer, runtime_answer)
            and not data_answers_equivalent(compiler_answer, simple_answer)
        )

    runtime_clean_multi = runtime_basis == "primary_and_independent_verification_agree" and runtime_tier == "multi_support" and not critical
    if runtime_clean_multi:
        return keep("clean_runtime_multi_support")

    if compiler_valid and simple_valid and data_answers_equivalent(compiler_answer, simple_answer):
        if runtime_basis in {"answer_type_mismatch", "correlated_verification_agreement", "executed_primary_code", "llm_or_failed_code"} or critical:
            return choose(
                "compiler_simple_agree",
                compiler_answer,
                "portfolio_compiler_simple_agree",
                "multi_support",
                "compiler:selection",
                "compiler and simple alternate agree against risky runtime evidence",
            )

    if runtime_basis == "answer_type_mismatch" and compiler_valid:
        return choose(
            "compiler",
            compiler_answer,
            "portfolio_compiler_type_repair",
            "finite_support",
            "compiler:selection",
            "runtime answer type mismatch and compiler selected a type-valid answer",
        )

    if runtime_basis == "llm_or_failed_code" and simple_valid:
        return choose(
            "simple_alternate",
            simple_answer,
            "portfolio_simple_failed_runtime_repair",
            "finite_support",
            "simple_alternate:result",
            "simple alternate selected because runtime had no reliable executed-code answer",
        )

    if (
        runtime_basis == "correlated_verification_agreement"
        and compiler_valid
        and simple_valid
        and data_answers_equivalent(simple_answer, compiler_answer)
        and not data_answers_equivalent(compiler_answer, runtime_answer)
    ):
        return choose(
            "compiler",
            compiler_answer,
            "portfolio_compiler_correlated_repair",
            "finite_support",
            "compiler:selection",
            "compiler and simple alternate agree against correlated runtime verification",
        )

    if simple_valid and critical:
        simple_report = build_semantic_risk_report(
            question=question,
            expected_answer_type=expected_answer_type,
            primary_code=simple_alternate_code,
            primary_result=simple_alternate_result,
            evidence_basis="executed_primary_code",
            data_artifacts=data_artifacts if (portfolio_variant_config.alternate_self_risk_check or portfolio_variant_config.mean_denominator_guard) else [],
            enable_mean_denominator_guard=portfolio_variant_config.mean_denominator_guard,
        ).to_dict()
        if simple_report.get("critical") and (
            portfolio_variant_config.alternate_self_risk_check or portfolio_variant_config.mean_denominator_guard
        ):
            guard_flags.extend([f"alternate_{flag}" for flag in simple_report.get("flags", [])])
            return keep(f"simple_alternate_semantic_risk:{sorted(simple_report.get('flags', []))}")
        if not simple_report.get("critical"):
            if compiler_vetoes_simple_alternate():
                guard_flags.append("compiler_veto_simple_alternate")
                return keep("compiler_veto_simple_alternate")
            return choose(
                "simple_alternate",
                simple_answer,
                "portfolio_simple_semantic_repair",
                "finite_support",
                "simple_alternate:result",
                f"simple alternate selected because runtime had critical semantic risks: {sorted(flags)}",
            )

    if simple_valid and runtime_basis == "executed_primary_code" and semantic_risk_report.get("fragile_question"):
        if compiler_vetoes_simple_alternate():
            guard_flags.append("compiler_veto_simple_alternate")
            return keep("compiler_veto_simple_alternate")
        return choose(
            "simple_alternate",
            simple_answer,
            "portfolio_simple_fragile_repair",
            "finite_support",
            "simple_alternate:result",
            "simple alternate selected for weak runtime evidence on fragile question",
        )

    return keep("no_portfolio_override_rule_matched")


def _run_sql_verifier_for_portfolio_selection(
    *,
    selected_answer: Any,
    expected_answer_type: str,
    data_files: list[Path],
    compiler_candidates: list[dict[str, Any]],
    compiler_results: list[dict[str, Any]],
    compiler_selection: dict[str, Any],
) -> dict[str, Any]:
    if selected_answer in {None, ""}:
        return {
            "attempted": False,
            "status": "not_applicable",
            "answer": None,
            "agrees_with_selected": None,
            "reason": "missing_selected_answer",
        }
    candidate_by_id = {candidate.get("candidate_id"): candidate for candidate in compiler_candidates}
    selected_ids = [candidate_id for candidate_id in compiler_selection.get("selected_candidate_ids", []) if candidate_id in candidate_by_id]
    if not selected_ids:
        selected_ids = [
            str(result.get("candidate_id"))
            for result in compiler_results
            if result.get("status") == "passed" and data_answers_equivalent(result.get("answer"), selected_answer)
        ]
    if not selected_ids:
        return {
            "attempted": False,
            "status": "not_expressible",
            "answer": None,
            "agrees_with_selected": None,
            "reason": "no_matching_compiler_candidate",
        }

    errors: list[str] = []
    for candidate_id in selected_ids:
        candidate = candidate_by_id.get(candidate_id)
        if not candidate:
            continue
        try:
            answer, sql = _execute_sql_for_compiler_candidate(candidate, data_files)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        except Exception as exc:  # pragma: no cover - defensive around sqlite/pandas edges
            errors.append(f"{type(exc).__name__}: {exc}")
            continue
        answer = _sql_scalar(answer)
        normalized = normalize_data_final_answer("SQL verifier selected answer", str(answer), expected_answer_type)
        sql_answer = normalized["answer"]
        agrees = bool(normalized.get("valid")) and data_answers_equivalent(sql_answer, selected_answer)
        return {
            "attempted": True,
            "status": "agreed" if agrees else "disagreed",
            "answer": sql_answer,
            "agrees_with_selected": agrees,
            "candidate_id": candidate_id,
            "sql": sql,
            "reason": "sql_verifier_completed",
        }
    return {
        "attempted": False,
        "status": "not_expressible",
        "answer": None,
        "agrees_with_selected": None,
        "reason": "; ".join(errors) if errors else "no_supported_compiler_candidate",
    }


def _execute_sql_for_compiler_candidate(candidate: dict[str, Any], data_files: list[Path]) -> tuple[Any, str]:
    file_path = Path(str(candidate.get("file_path") or ""))
    if not file_path.exists():
        for path in data_files:
            if path.name == file_path.name:
                file_path = path
                break
    if not file_path.exists():
        raise ValueError("candidate_file_not_found")

    intent = str(candidate.get("intent") or "")
    target = candidate.get("target_column")
    groupby = candidate.get("groupby_column")
    aggregation = candidate.get("aggregation")
    filters = candidate.get("filters") or []
    where_sql, params = _sql_where_clause(filters)
    where = f" WHERE {where_sql}" if where_sql else ""
    table = "data"

    df = pd.read_csv(file_path)
    conn = sqlite3.connect(":memory:")
    try:
        df.to_sql(table, conn, index=False, if_exists="replace")
        if intent in {"exists", "any_condition", "count_filter"}:
            sql = f"SELECT COUNT(*) FROM {table}{where}"
            count = conn.execute(sql, params).fetchone()[0]
            return (bool(count > 0) if intent in {"exists", "any_condition"} else int(count), sql)
        if intent == "all_condition":
            sql = f"SELECT COUNT(*) FROM {table}{where}"
            matched = conn.execute(sql, params).fetchone()[0]
            total = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            return bool(total > 0 and matched == total), sql
        if intent == "unique_count" and target:
            sql = f"SELECT COUNT(DISTINCT {_qid(target)}) FROM {table}{where}"
            return int(conn.execute(sql, params).fetchone()[0]), sql
        if intent in {"sum", "mean", "min", "max"} and target:
            function = {"sum": "SUM", "mean": "AVG", "min": "MIN", "max": "MAX"}[intent]
            sql = f"SELECT {function}(CAST({_qid(target)} AS REAL)) FROM {table}{where}"
            return conn.execute(sql, params).fetchone()[0], sql
        if intent in {"most_common", "least_common"} and groupby:
            order = "DESC" if intent == "most_common" else "ASC"
            sql = (
                f"SELECT CAST({_qid(groupby)} AS TEXT) AS key, COUNT(*) AS value FROM {table}{where} "
                f"GROUP BY key ORDER BY value {order}, key ASC LIMIT 1"
            )
            row = conn.execute(sql, params).fetchone()
            return row[0] if row else None, sql
        if intent in {"argmax", "argmin"} and groupby:
            order = "DESC" if intent == "argmax" else "ASC"
            if aggregation == "count" or not target:
                expression = "COUNT(*)"
            else:
                function = {"sum": "SUM", "mean": "AVG", "min": "MIN", "max": "MAX"}.get(str(aggregation), "COUNT")
                expression = f"{function}(CAST({_qid(target)} AS REAL))" if function != "COUNT" else "COUNT(*)"
            sql = (
                f"SELECT CAST({_qid(groupby)} AS TEXT) AS key, {expression} AS value FROM {table}{where} "
                f"GROUP BY key ORDER BY value {order}, key ASC LIMIT 1"
            )
            row = conn.execute(sql, params).fetchone()
            return row[0] if row else None, sql
        if intent == "aggregate_threshold_check" and target:
            function = {"sum": "SUM", "mean": "AVG", "min": "MIN", "max": "MAX"}.get(str(aggregation), "COUNT")
            expression = f"{function}(CAST({_qid(target)} AS REAL))" if function != "COUNT" else "COUNT(*)"
            sql = f"SELECT {expression} FROM {table}{where}"
            value = conn.execute(sql, params).fetchone()[0]
            grounding = candidate.get("grounding") or {}
            threshold = float(grounding.get("threshold"))
            comparator = grounding.get("comparator")
            return _compare_numeric(float(value), comparator, threshold), sql
    finally:
        conn.close()
    raise ValueError(f"unsupported_sql_intent:{intent}")


def _sql_where_clause(filters: list[dict[str, Any]]) -> tuple[str, list[Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    for spec in filters:
        column = spec.get("column")
        op = spec.get("op")
        value = spec.get("value")
        if not column:
            continue
        column_sql = _qid(str(column))
        if op in {">", ">=", "<", "<=", "==num"}:
            comparator = "=" if op == "==num" else str(op)
            clauses.append(f"CAST({column_sql} AS REAL) {comparator} ?")
            params.append(float(value))
        elif op == "bool":
            truth_values = ("true", "yes", "1") if bool(value) else ("false", "no", "0")
            placeholders = ",".join("?" for _ in truth_values)
            clauses.append(f"LOWER(TRIM(CAST({column_sql} AS TEXT))) IN ({placeholders})")
            params.extend(truth_values)
        elif op == "nonzero":
            clauses.append(f"COALESCE(CAST({column_sql} AS REAL), 0) != 0")
        else:
            clauses.append(f"LOWER(TRIM(CAST({column_sql} AS TEXT))) = LOWER(TRIM(CAST(? AS TEXT)))")
            params.append(value)
    return " AND ".join(clauses), params


def _qid(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _compare_numeric(value: float, comparator: str | None, threshold: float) -> bool:
    if comparator == ">":
        return value > threshold
    if comparator == ">=":
        return value >= threshold
    if comparator == "<":
        return value < threshold
    if comparator == "<=":
        return value <= threshold
    return value == threshold


def _sql_scalar(value: Any) -> Any:
    try:
        if hasattr(value, "item"):
            value = value.item()
    except Exception:
        pass
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _portfolio_material_change(runtime_answer: str | None, candidate_answer: str | None, flags: set[str]) -> bool:
    if candidate_answer in {None, ""}:
        return False
    if runtime_answer in {None, ""}:
        return True
    if str(candidate_answer).strip() == str(runtime_answer).strip():
        return False
    if "rounded_mean" in flags and _numeric_precision(candidate_answer) > _numeric_precision(runtime_answer):
        return True
    return not data_answers_equivalent(candidate_answer, runtime_answer)


def _numeric_precision(value: Any) -> int:
    text = str(value).strip()
    match = re.fullmatch(r"[-+]?\d+\.(\d+)", text.replace(",", ""))
    if not match:
        return 0
    return len(match.group(1).rstrip("0"))


def _compact_data_skill_context() -> str:
    return "\n".join(
        [
            "RESEARCH CHECKS",
            "- inspect_schema_first: use actual column names from the artifact context.",
            "- groupby_and_rank: for top/best/count questions, group, aggregate, then sort.",
            "- check_missing_values: handle nulls before ranking, averaging, or filtering.",
            "- boolean_dtype: if a column dtype is bool, filter with True/False values, not string literals.",
            "- validate_units_and_denominators: for rates/averages, verify denominator and scale.",
        ]
    )


def _extract_code_from_json(text: str) -> str | None:
    return _extract_json_field(text, "python_code") or _extract_json_field(text, "code")


def _extract_beam_candidate_codes(text: str, beam_width: int = 3) -> list[dict[str, str]]:
    stripped = _strip_json_wrapper(text)
    data: Any = None
    for candidate_text in [stripped, _json_object_substring(stripped)]:
        if not candidate_text:
            continue
        try:
            data = json.loads(candidate_text)
            break
        except Exception:
            continue
    candidates: list[dict[str, str]] = []
    if isinstance(data, dict) and isinstance(data.get("candidates"), list):
        for index, item in enumerate(data["candidates"], start=1):
            if not isinstance(item, dict):
                continue
            code = item.get("python_code") or item.get("code")
            if not code:
                continue
            candidates.append(
                {
                    "candidate_id": str(item.get("candidate_id") or f"beam_{index}"),
                    "strategy": str(item.get("strategy") or f"candidate_{index}"),
                    "python_code": str(code).strip(),
                }
            )
            if len(candidates) >= beam_width:
                return candidates
        if candidates:
            return candidates[:beam_width]
    candidates.extend(_extract_malformed_beam_candidates(text, start_index=len(candidates) + 1))
    if len(candidates) >= beam_width:
        return candidates[:beam_width]
    fenced = re.findall(r"```(?:python)?\s*\n?(.*?)```", text or "", flags=re.I | re.S)
    for index, code in enumerate(fenced, start=1):
        cleaned = code.strip()
        if not cleaned or cleaned.lower().startswith("json"):
            continue
        candidates.append(
            {
                "candidate_id": f"beam_{len(candidates) + 1}",
                "strategy": f"fenced_candidate_{index}",
                "python_code": cleaned,
            }
        )
        if len(candidates) >= beam_width:
            break
    return candidates[:beam_width]


def _extract_malformed_beam_candidates(text: str, start_index: int = 1) -> list[dict[str, str]]:
    """Recover python_code strings from Qwen-style almost-JSON beam output."""
    if not text:
        return []
    decoder = json.JSONDecoder()
    recovered: list[dict[str, str]] = []
    for match in re.finditer(r'"python_code"\s*:\s*"', text):
        start = match.end() - 1
        try:
            code, end_offset = decoder.raw_decode(text[start:])
        except Exception:
            continue
        prefix = text[max(0, match.start() - 300):match.start()]
        candidate_id_matches = re.findall(r'"candidate_id"\s*:\s*"([^"]+)"', prefix)
        strategy_matches = re.findall(r'"strategy\\?"?\s*:\s*\\?"([^"\\]+)', prefix)
        candidate_number = start_index + len(recovered)
        recovered.append(
            {
                "candidate_id": candidate_id_matches[-1] if candidate_id_matches else f"beam_{candidate_number}",
                "strategy": strategy_matches[-1] if strategy_matches else f"recovered_candidate_{candidate_number}",
                "python_code": str(code).strip(),
            }
        )
    return recovered


def _json_object_substring(text: str) -> str | None:
    match = re.search(r"\{.*\}", text or "", flags=re.S)
    return match.group(0) if match else None


def _extract_json_field(text: str, field: str) -> str | None:
    text = _strip_json_wrapper(text)
    try:
        data = json.loads(text)
        code = data.get(field)
        return str(code).strip() if code else None
    except Exception:
        match = re.search(r"\{.*\}", text, flags=re.S)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
            code = data.get(field)
            return str(code).strip() if code else None
        except Exception:
            return None


def _strip_json_wrapper(text: str) -> str:
    if not text:
        return ""
    stripped = text.strip()
    fenced = re.search(r"```([A-Za-z0-9_-]*)\s*\n?(.*?)```", stripped, flags=re.I | re.S)
    if fenced and (fenced.group(1) or "").strip().lower() == "json":
        return fenced.group(2).strip()
    if stripped.lower().startswith("json\n"):
        return stripped.split("\n", 1)[1].strip()
    return stripped


def _extract_data_answer(text: str) -> str | None:
    return extract_answer_from_output(text)


def infer_expected_answer_type(question: str, metadata: dict[str, Any] | None = None) -> str:
    metadata_type = str((metadata or {}).get("type") or "").strip().lower()
    if metadata_type in {"boolean", "number", "category"}:
        return metadata_type
    lower = question.strip().lower()
    if re.match(r"^(is|does|do|are|was|were|can|has|have|did)\b", lower):
        return "boolean"
    if re.match(r"^(how many|how much|what is the total|what's the total|what is the average|what's the average|count)\b", lower):
        return "number"
    if re.match(r"^(what is|what's)\s+the\s+(rank|age|count|number|total|average|sum)\b", lower):
        return "number"
    return "category"


def normalize_data_final_answer(question: str, answer: str | None, expected_answer_type: str | None = None) -> dict[str, Any]:
    expected = expected_answer_type or infer_expected_answer_type(question)
    if answer is None:
        return {"answer": None, "expected_answer_type": expected, "valid": False, "mismatch_reason": "missing_answer"}
    text = _scalarize_answer_text(str(answer).strip().strip("`").strip(" \t\r\n.,;:"))
    if expected == "boolean":
        canonical = _canonical_boolean_text(text)
        if canonical is None:
            return {
                "answer": text,
                "expected_answer_type": expected,
                "valid": False,
                "mismatch_reason": "answer_type_mismatch",
            }
        return {"answer": canonical, "expected_answer_type": expected, "valid": True, "mismatch_reason": None}
    if expected == "number" and not _looks_numeric_answer(text):
        return {
            "answer": text,
            "expected_answer_type": expected,
            "valid": False,
            "mismatch_reason": "answer_type_mismatch",
        }
    return {"answer": text, "expected_answer_type": expected, "valid": bool(text), "mismatch_reason": None if text else "missing_answer"}


def _scalarize_answer_text(text: str) -> str:
    if not text:
        return text
    stripped = text.strip()
    try:
        parsed = ast.literal_eval(stripped)
    except Exception:
        return stripped
    if isinstance(parsed, (list, tuple)) and len(parsed) == 1:
        return str(parsed[0]).strip()
    return stripped


def _candidate_type_valid(validation: dict[str, Any]) -> bool:
    return bool(validation.get("valid")) and validation.get("mismatch_reason") != "answer_type_mismatch"


def _canonical_boolean_text(text: str) -> str | None:
    lowered = text.strip().lower()
    if lowered in {"true", "yes", "y", "yeah", "correct"}:
        return "True"
    if lowered in {"false", "no", "n", "incorrect"}:
        return "False"
    return None


def _looks_numeric_answer(text: str) -> bool:
    cleaned = text.strip().replace(",", "").removeprefix("$")
    if cleaned.endswith("%"):
        cleaned = cleaned[:-1]
    return bool(re.fullmatch(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)", cleaned))


def _correlated_verification_risk(
    question: str,
    analysis_code: str | None,
    verification_code: str | None,
    expected_answer_type: str,
) -> bool:
    if not analysis_code or not verification_code:
        return False
    primary_tokens = _code_grounding_tokens(analysis_code)
    verification_tokens = _code_grounding_tokens(verification_code)
    if not primary_tokens or not verification_tokens:
        return False
    overlap = len(primary_tokens & verification_tokens) / max(1, len(primary_tokens | verification_tokens))
    primary_ops = _suspicious_code_ops(analysis_code)
    verification_ops = _suspicious_code_ops(verification_code)
    shared_ops = primary_ops & verification_ops
    lower = question.lower()
    question_is_fragile = any(
        phrase in lower
        for phrase in (
            "is ",
            "are ",
            "does ",
            "do ",
            "did ",
            "most",
            "least",
            "average",
            "mean",
            "unique",
            "midnight",
            "noon",
            "without any",
            "above",
            "below",
        )
    )
    if expected_answer_type == "boolean" and overlap >= 0.7 and shared_ops:
        return True
    return bool(question_is_fragile and overlap >= 0.85 and shared_ops)


def _code_grounding_tokens(code: str) -> set[str]:
    quoted = {item.lower().strip() for item in re.findall(r"""["']([^"'\n]{2,80})["']""", code)}
    columns = {item.lower().strip() for item in re.findall(r"""\[\s*["']([^"'\n]+)["']\s*\]""", code)}
    return {item for item in quoted | columns if item and "final answer" not in item}


def _suspicious_code_ops(code: str) -> set[str]:
    lower = code.lower()
    ops = set()
    for op in ("value_counts", "groupby", "nunique", ".mean", ".sum", ".min", ".max", "==", ".str.contains", "sort_values"):
        if op in lower:
            ops.add(op)
    return ops


def _common_cwd(files: list[Path]) -> Path | None:
    if not files:
        return None
    try:
        return Path(os.path.commonpath([str(path.parent) for path in files]))
    except Exception:
        return files[0].parent


def _passed_data_checks(execution: dict[str, Any], verification: dict[str, Any], independent_verification_passed: bool) -> list[str]:
    checks = []
    if execution.get("status") == "passed":
        checks.append("primary_python_execution")
    if independent_verification_passed:
        checks.append("independent_verification_execution")
    return checks


def _failed_data_checks(execution: dict[str, Any], verification: dict[str, Any], mode: str, evidence_basis: str) -> list[str]:
    checks = []
    if execution.get("status") != "passed":
        checks.append("primary_python_execution")
    if mode in RESEARCH_DATA_MODES and verification.get("status") not in {"passed", "not_run"}:
        checks.append("independent_verification_execution")
    if evidence_basis == "answer_type_mismatch":
        checks.append("answer_type_mismatch")
    if evidence_basis == "correlated_verification_agreement":
        checks.append("correlated_verification")
    if evidence_basis == "audited_multi_support_risk":
        checks.append("multisupport_audit_risk")
    return checks


def _evidence_summary(basis: str) -> str:
    return {
        "primary_and_independent_verification_agree": "Primary analysis and independent verification agreed.",
        "correlated_verification_agreement": "Primary analysis and verification agreed, but their grounding looked correlated, so support was not promoted to multi-support.",
        "independent_verification_override": "Independent verification contradicted the primary result and supplied the selected answer.",
        "executed_primary_code": "Answer came from executed analysis code without independent verification.",
        "answer_type_mismatch": "Primary analysis and independent verification agreed on an answer with the wrong expected type.",
        "portfolio_compiler_type_repair": "Portfolio selector replaced a type-mismatched runtime answer with a type-valid compiler answer.",
        "portfolio_compiler_correlated_repair": "Portfolio selector replaced correlated runtime evidence with a disagreeing type-valid compiler answer.",
        "portfolio_compiler_simple_agree": "Portfolio selector chose the answer where compiler and simple alternate agreed against risky runtime evidence.",
        "portfolio_simple_semantic_repair": "Portfolio selector chose a simple alternate answer because runtime evidence had critical semantic risk.",
        "portfolio_simple_fragile_repair": "Portfolio selector chose a simple alternate answer on a fragile question with weak runtime evidence.",
        "portfolio_simple_failed_runtime_repair": "Portfolio selector chose a simple alternate answer because runtime had no reliable executed-code answer.",
        "failed_only_simple_repair": "Failed-only repair chose a simple alternate answer because normal research runtime had failed, no-code, or empty evidence.",
        "failed_only_simple_repair_abstained": "Failed-only repair was attempted but did not produce a valid scalar answer.",
        "audited_multi_support_risk": "Multi-support audit demoted apparently strong agreement because the agreement looked semantically risky.",
        "multisupport_audit_simple_repair": "Multi-support audit selected a targeted simple alternate answer after detecting high-risk false agreement.",
        "consensus_candidates_agree": "Two independently generated consensus code candidates agreed against risky runtime evidence.",
        "consensus_runtime_agree": "Consensus code candidates agreed with the runtime answer, strengthening support without changing the answer.",
        "consensus_single_valid_failed_runtime": "One consensus code candidate produced a valid scalar answer when runtime evidence was failed or type-invalid.",
        "llm_or_failed_code": "No reliable executed-code evidence supported the answer.",
        "llm_only": "Answer came from model text only.",
    }.get(basis, basis)
