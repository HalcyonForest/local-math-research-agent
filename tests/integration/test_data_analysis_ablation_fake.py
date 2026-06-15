from __future__ import annotations

import json

from langgraph_math_research_agent.config import load_config
from langgraph_math_research_agent.evaluation.ablations import run_ablation
from langgraph_math_research_agent.models import create_model


def test_fake_data_analysis_ablation_writes_outputs(tmp_path):
    cfg = load_config("configs/fake_data_analysis.yaml", {"output_dir": str(tmp_path), "max_examples": 3})
    modes = ["data_strong_prompt", "data_python_tool", "data_research_runtime"]
    metrics = run_ablation(create_model(cfg), cfg, modes, tmp_path)
    assert set(modes).issubset(metrics)
    assert metrics["data_python_tool"]["accuracy"] == 1.0
    assert metrics["data_research_runtime"]["code_execution_success_rate"] == 1.0
    assert (tmp_path / "report.md").exists()
    row = json.loads((tmp_path / "data_research_runtime" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["data_artifact_count"] >= 2
    assert row["code_execution_passed"] is True
