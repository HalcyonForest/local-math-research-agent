from __future__ import annotations

import json

from langgraph_math_research_agent.config import load_config
from langgraph_math_research_agent.evaluation.ablations import run_ablation
from langgraph_math_research_agent.models import create_model


def test_adaptive_strategy_fake_ablation_outputs_fields(tmp_path):
    cfg = load_config("configs/fake_model.yaml", {"output_dir": str(tmp_path), "max_examples": 2})
    modes = [
        "adaptive_tools_or_strategy",
        "adaptive_tools_or_minimal_strategy",
        "adaptive_random_minimal_strategy",
        "adaptive_wrong_domain_minimal_strategy",
        "adaptive_tools_or_strategy_names_only",
    ]
    metrics = run_ablation(create_model(cfg), cfg, modes, tmp_path)
    assert set(modes).issubset(metrics)
    assert (tmp_path / "adaptive_strategy_audit.md").exists()
    row = json.loads((tmp_path / "adaptive_tools_or_strategy" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert "adaptive_route" in row
    assert "adaptive_route_reason" in row
    assert "strategy_injected" in row
    assert "adaptive_route_counts" in metrics["adaptive_tools_or_strategy"]
    assert "adaptive_route_counts" in metrics["adaptive_tools_or_minimal_strategy"]
