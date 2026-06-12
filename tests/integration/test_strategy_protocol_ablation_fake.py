from __future__ import annotations

import json

from langgraph_math_research_agent.config import load_config
from langgraph_math_research_agent.evaluation.ablations import run_ablation
from langgraph_math_research_agent.models import create_model


def test_strategy_protocol_fake_ablation_creates_outputs(tmp_path):
    cfg = load_config("configs/fake_model.yaml", {"output_dir": str(tmp_path), "max_examples": 2})
    modes = ["strategy_protocols_only", "random_strategy_protocols", "wrong_domain_strategy_protocols"]
    metrics = run_ablation(create_model(cfg), cfg, modes, tmp_path)
    assert set(modes).issubset(metrics)
    assert (tmp_path / "strategy_protocol_audit.md").exists()
    row = json.loads((tmp_path / "strategy_protocols_only" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert "selected_protocol_ids" in row
    assert "protocol_artifact_count" in row
    assert (tmp_path / "strategy_protocols_only" / "traces.jsonl").exists()


def test_strategy_protocol_prediction_has_no_target_in_runtime_protocol_fields(tmp_path):
    cfg = load_config("configs/fake_model.yaml", {"output_dir": str(tmp_path), "max_examples": 1})
    run_ablation(create_model(cfg), cfg, ["strategy_protocols_only"], tmp_path)
    row = json.loads((tmp_path / "strategy_protocols_only" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    runtime_blob = json.dumps({
        "protocol_executions": row.get("protocol_executions"),
        "protocol_artifacts": row.get("protocol_artifacts"),
        "candidate_selection": row.get("candidate_selection"),
    }, default=str)
    assert "canonical_target" not in runtime_blob
    assert "normalized_target" not in runtime_blob
    assert "target_answer" not in runtime_blob
