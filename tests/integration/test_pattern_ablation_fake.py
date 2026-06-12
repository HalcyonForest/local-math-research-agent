from __future__ import annotations

import json

from langgraph_math_research_agent.config import load_config
from langgraph_math_research_agent.evaluation.ablations import run_ablation
from langgraph_math_research_agent.models import create_model


def test_pattern_ablation_fake_writes_outputs(tmp_path):
    cfg = load_config("configs/fake_model.yaml", {"output_dir": str(tmp_path), "max_examples": 2})
    modes = ["pattern_runtime_only", "adaptive_tools_or_pattern", "adaptive_tools_or_strategy_or_pattern"]
    metrics = run_ablation(create_model(cfg), cfg, modes, tmp_path)
    assert set(modes).issubset(metrics)
    assert (tmp_path / "pattern_runtime_audit.md").exists()
    row = json.loads((tmp_path / "pattern_runtime_only" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert "pattern_artifacts" in row
    assert "pattern_applicable" in row
    assert "pattern_applicable_count" in metrics["pattern_runtime_only"]
