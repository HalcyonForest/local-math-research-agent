from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class HarnessConfig:
    model_backend: str = "fake"
    model_name: str = "scripted-fake"
    base_url: str | None = None
    api_key: str | None = None
    temperature: float = 0.0
    max_tokens: int = 1024
    dataset_path: str = "tests/fixtures/tiny_math.jsonl"
    split: str = "fixture_2"
    max_examples: int = 2
    max_llm_calls_per_problem: int = 8
    max_planner_calls_per_problem: int = 1
    max_solver_calls_per_problem: int | None = None
    max_critic_calls_per_problem: int = 1
    max_repair_attempts_per_problem: int = 1
    max_tool_calls_per_problem: int = 4
    max_runtime_sec_per_problem: int = 30
    enable_checkpoints: bool = True
    enable_semantic_cache: bool = True
    enable_planner: bool = True
    enable_deterministic_tools: bool = True
    enable_strategy_retrieval: bool = False
    strategy_banks: list[str] = field(default_factory=lambda: ["research_paradigms", "olympiad_techniques"])
    strategy_control: str = "relevant"
    max_strategy_cards: int = 5
    strategy_selection_profile: str = "standard"
    strategy_context_style: str = "standard"
    enable_strategy_protocols: bool = False
    max_strategy_protocols: int = 2
    strategy_protocol_control: str = "relevant"
    enable_adaptive_strategy: bool = False
    adaptive_strategy_control: str = "relevant"
    enable_pattern_discovery: bool = False
    max_pattern_tools: int = 3
    pattern_control: str = "relevant"
    conservative_candidate_selection: bool = False
    enable_visualization: bool = True
    enable_verifier_gates: bool = True
    output_dir: str = "runs/fake"
    random_seed: int | None = 7
    benchmark_type: str = "math"
    extra: dict[str, Any] = field(default_factory=dict)


def load_config(path: str | Path | None = None, overrides: dict[str, Any] | None = None) -> HarnessConfig:
    data: dict[str, Any] = {}
    config_root: Path | None = None
    if path:
        requested_path = Path(path).expanduser()
        config_path = requested_path.resolve()
        if not config_path.exists() and not requested_path.is_absolute():
            project_root = Path(__file__).resolve().parents[2]
            candidate = project_root / requested_path
            if candidate.exists():
                config_path = candidate
        config_root = config_path.parent.parent if config_path.parent.name == "configs" else config_path.parent
        with config_path.open("r", encoding="utf-8") as f:
            loaded = yaml.safe_load(f) or {}
            data.update(loaded)
    if overrides:
        data.update({k: v for k, v in overrides.items() if v is not None})
    known = {field.name for field in HarnessConfig.__dataclass_fields__.values()}
    core = {k: v for k, v in data.items() if k in known}
    extra = {k: v for k, v in data.items() if k not in known}
    cfg = HarnessConfig(**core)
    cfg.extra.update(extra)
    if config_root and cfg.dataset_path and not Path(cfg.dataset_path).expanduser().is_absolute():
        cfg.dataset_path = str(config_root / cfg.dataset_path)
    return cfg
