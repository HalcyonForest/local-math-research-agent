from __future__ import annotations

import json

from langgraph_math_research_agent.config import load_config
from langgraph_math_research_agent.evaluation.ablations import run_ablation
from langgraph_math_research_agent.models import create_model


def test_strategy_fake_ablation_creates_strategy_outputs(tmp_path):
    cfg = load_config("configs/fake_model.yaml", {"output_dir": str(tmp_path), "max_examples": 2})
    modes = ["strategy_paradigms_only", "strategy_techniques_only", "strategy_all_no_tools", "random_strategy_cards", "wrong_domain_strategy_cards"]
    metrics = run_ablation(create_model(cfg), cfg, modes, tmp_path)
    assert set(modes).issubset(metrics)
    assert (tmp_path / "strategy_retrieval_audit.md").exists()
    row = json.loads((tmp_path / "strategy_all_no_tools" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert "selected_strategy_ids" in row
    assert "strategy_context_chars" in row
