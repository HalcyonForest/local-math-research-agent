from __future__ import annotations

from langgraph_math_research_agent.config import load_config
from langgraph_math_research_agent.evaluation.ablations import run_ablation
from langgraph_math_research_agent.models import create_model


def test_fake_ablation_creates_metrics_and_reports(tmp_path):
    cfg = load_config("configs/fake_model.yaml", {"output_dir": str(tmp_path), "max_examples": 2})
    metrics = run_ablation(create_model(cfg), cfg, ["bare", "strong_prompt", "python_tool", "full_langgraph_harness"], tmp_path)
    assert "full_langgraph_harness" in metrics
    assert (tmp_path / "full_langgraph_harness" / "metrics.json").exists()
    assert (tmp_path / "report.md").exists()
    assert (tmp_path / "ablation_table.csv").exists()


def test_fake_contribution_ablation_modes(tmp_path):
    cfg = load_config("configs/fake_model.yaml", {"output_dir": str(tmp_path), "max_examples": 2})
    modes = ["full_no_tools", "full_tools_no_repair", "full_tools_direct_repair", "full_tools_repair_critic", "full_all"]
    metrics = run_ablation(create_model(cfg), cfg, modes, tmp_path)
    assert set(modes).issubset(metrics)
    assert (tmp_path / "full_no_tools" / "predictions.jsonl").exists()
    assert metrics["full_no_tools"]["avg_tool_calls"] == 0
    assert "solved_by_counts" in metrics["full_all"]
