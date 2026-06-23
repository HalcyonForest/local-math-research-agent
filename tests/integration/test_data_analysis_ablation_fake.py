from __future__ import annotations

import json
import pytest

from langgraph_math_research_agent.config import load_config
from langgraph_math_research_agent.evaluation.ablations import run_ablation
from langgraph_math_research_agent.models import create_model


def test_fake_data_analysis_ablation_writes_outputs(tmp_path):
    cfg = load_config(
        "configs/fake_data_analysis.yaml",
        {"output_dir": str(tmp_path), "max_examples": 3, "disable_data_mode_cache": True},
    )
    modes = [
        "data_bare",
        "data_raw_with_data",
        "data_strong_prompt",
        "data_python_tool",
        "data_research_runtime",
        "data_research_runtime_failed_only_repair_v1",
        "data_research_runtime_beam_repair_v1",
        "data_research_runtime_step_tools_v1",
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
        "data_research_runtime_playbook_v1",
    ]
    metrics = run_ablation(create_model(cfg), cfg, modes, tmp_path)
    assert set(modes).issubset(metrics)
    assert metrics["data_bare"]["avg_tool_calls"] == 0.0
    assert metrics["data_bare"]["analysis_plan_rate"] == 0.0
    assert metrics["data_raw_with_data"]["avg_tool_calls"] == 0.0
    assert metrics["data_raw_with_data"]["analysis_plan_rate"] == 0.0
    assert metrics["data_python_tool"]["accuracy"] == 1.0
    assert metrics["data_research_runtime"]["code_execution_success_rate"] == 1.0
    assert metrics["data_python_tool"]["analysis_plan_rate"] == 0.0
    assert metrics["data_research_runtime"]["analysis_plan_rate"] == 1.0
    assert metrics["data_research_runtime"]["independent_verification_rate"] == 1.0
    assert metrics["data_research_runtime"]["independent_verification_pass_rate"] == 1.0
    assert metrics["data_research_runtime"]["evidence_selection_rate"] == 1.0
    assert metrics["data_research_runtime_failed_only_repair_v1"]["analysis_plan_rate"] == 1.0
    assert metrics["data_research_runtime_failed_only_repair_v1"]["compiler_applicable_rate"] == 0.0
    assert "failed_only_repair_attempt_rate" in metrics["data_research_runtime_failed_only_repair_v1"]
    assert metrics["data_research_runtime_beam_repair_v1"]["compiler_applicable_rate"] > 0.0
    assert "beam_attempt_rate" in metrics["data_research_runtime_beam_repair_v1"]
    assert metrics["data_research_runtime_step_tools_v1"]["grounding_probe_rate"] == 1.0
    assert metrics["data_research_runtime_step_tools_v1"]["step_plan_rate"] == 1.0
    assert metrics["data_research_runtime_step_tools_v1"]["step_outputs_present_rate"] == 1.0
    assert metrics["data_research_runtime_step_tools_v1"]["step_validation_pass_rate"] == 1.0
    assert metrics["data_research_runtime"]["avg_research_artifact_count"] > metrics["data_python_tool"]["avg_research_artifact_count"]
    assert metrics["data_query_compiler_only"]["avg_llm_calls"] == 0.0
    assert metrics["data_query_compiler_only"]["compiler_selection_rate"] > 0.0
    assert metrics["data_research_runtime_compiler"]["compiler_applicable_rate"] > 0.0
    assert metrics["data_research_runtime_portfolio_v1"]["compiler_applicable_rate"] > 0.0
    assert "portfolio_override_count" in metrics["data_research_runtime_portfolio_v1"]
    assert "simple_alternate_execution_rate" in metrics["data_research_runtime_portfolio_v1"]
    assert metrics["data_research_runtime_portfolio_v2"]["compiler_applicable_rate"] > 0.0
    assert metrics["data_research_runtime_portfolio_v2_beam_v1"]["compiler_applicable_rate"] > 0.0
    assert "beam_attempt_rate" in metrics["data_research_runtime_portfolio_v2_beam_v1"]
    assert metrics["data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1"]["portfolio_variant_counts"] == {
        "portfolio_v2_beam_v1_multisupport_audit_v1": 3
    }
    assert metrics["data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1"][
        "portfolio_variant_feature_counts"
    ] == {"multisupport_audit": 3}
    assert "multisupport_audit_applicable_rate" in metrics[
        "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1"
    ]
    assert metrics["data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1"]["portfolio_variant_counts"] == {
        "portfolio_v2_beam_v1_multisupport_audit_v1_1": 3
    }
    assert metrics["data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1"][
        "portfolio_variant_feature_counts"
    ] == {"multisupport_audit": 3, "multisupport_audit_null_answer": 3}
    assert metrics["data_research_runtime_portfolio_v2_beam_v2"]["portfolio_variant_counts"] == {"portfolio_v2_beam_v2": 3}
    assert metrics["data_research_runtime_portfolio_v2_beam_v2"]["portfolio_variant_feature_counts"] == {
        "beam_fragile_clean_multisupport": 3
    }
    assert metrics["data_research_runtime_portfolio_v2_beam_v3"]["portfolio_variant_counts"] == {
        "portfolio_v2_beam_v3": 3
    }
    assert metrics["data_research_runtime_portfolio_v2_beam_v3"]["portfolio_variant_feature_counts"] == {
        "beam_fragile_clean_multisupport": 3,
        "beam_clean_multisupport_diagnostic_only": 3,
    }
    assert metrics["data_research_runtime_portfolio_v2_beam_v4"]["portfolio_variant_counts"] == {
        "portfolio_v2_beam_v4": 3
    }
    assert metrics["data_research_runtime_portfolio_v2_beam_v4"]["portfolio_variant_feature_counts"] == {
        "beam_fragile_clean_multisupport": 3,
        "beam_clean_multisupport_diagnostic_only": 3,
        "compiler_veto_simple_alternate": 3,
    }
    assert metrics["data_research_runtime_portfolio_v2_beam_v2_step_tools_v1"]["portfolio_variant_counts"] == {
        "portfolio_v2_beam_v2_step_tools_v1": 3
    }
    assert metrics["data_research_runtime_portfolio_v2_beam_v2_step_tools_v1"]["grounding_probe_rate"] == 1.0
    assert "step_validation_failure_counts" in metrics["data_research_runtime_portfolio_v2_beam_v2_step_tools_v1"]
    assert metrics["data_research_runtime_portfolio_v2_e1"]["portfolio_variant_counts"] == {"portfolio_v2_e1": 3}
    assert metrics["data_research_runtime_portfolio_v2_e2"]["compiler_selection_basis_counts"]
    assert metrics["data_research_runtime_portfolio_v2_e3"]["portfolio_variant_feature_counts"] == {"boolean_forced_compiler": 3}
    assert metrics["data_research_runtime_portfolio_v2_e4"]["portfolio_variant_feature_counts"] == {"negation_polarity_check": 3}
    assert metrics["data_research_runtime_portfolio_v2_e5"]["portfolio_variant_feature_counts"] == {"mean_denominator_guard": 3}
    assert "sql_verifier_attempt_rate" in metrics["data_research_runtime_portfolio_v2_e6"]
    assert "consensus_attempt_rate" in metrics["data_research_runtime_consensus_v1"]
    assert "consensus_override_count" in metrics["data_research_runtime_consensus_v1"]
    assert metrics["data_research_runtime_expert_cards"]["expert_card_injection_rate"] == 1.0
    assert metrics["data_research_runtime_expert_cards"]["avg_expert_card_count"] > 0
    assert metrics["data_research_runtime_playbook_v1"]["playbook_selection_rate"] == 1.0
    assert metrics["data_research_runtime_playbook_v1"]["avg_playbook_context_chars"] > 0
    assert "playbook_obligation_pass_rate" in metrics["data_research_runtime_playbook_v1"]
    assert (tmp_path / "report.md").exists()
    assert (tmp_path / "run_manifest.json").exists()
    manifest = json.loads((tmp_path / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["benchmark_type"] == "data_analysis"
    assert manifest["dataset"]["task_ids"] == ["da_tiny_1", "da_tiny_2", "da_tiny_3"]
    assert "source_hash" in manifest["hashes"]
    row = json.loads((tmp_path / "data_research_runtime" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["data_artifact_count"] >= 2
    assert row["code_execution_passed"] is True
    assert row["analysis_plan_present"] is True
    assert row["independent_verification_passed"] is True
    assert row["evidence_tier"] == "multi_support"
    assert row["hypothesis_count"] >= 2
    compiler_row = json.loads((tmp_path / "data_query_compiler_only" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert compiler_row["compiler_candidate_count"] > 0
    assert compiler_row["compiler_selected"] is True
    assert compiler_row["compiler_artifact_count"] >= 3
    portfolio_row = json.loads((tmp_path / "data_research_runtime_portfolio_v1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert "semantic_risk_report" in portfolio_row
    assert "portfolio_selection" in portfolio_row
    assert "portfolio_selected_source" in portfolio_row
    portfolio_beam_row = json.loads((tmp_path / "data_research_runtime_portfolio_v2_beam_v1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert portfolio_beam_row["portfolio_variant_id"] == "portfolio_v2_beam_v1"
    assert "beam_results" in portfolio_beam_row
    assert "beam_attempted" in portfolio_beam_row
    audit_row = json.loads(
        (
            tmp_path
            / "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1"
            / "predictions.jsonl"
        )
        .read_text(encoding="utf-8")
        .splitlines()[0]
    )
    assert audit_row["portfolio_variant_id"] == "portfolio_v2_beam_v1_multisupport_audit_v1"
    assert audit_row["portfolio_variant_features"] == ["multisupport_audit"]
    assert "multisupport_audit_report" in audit_row
    assert "multisupport_audit_applicable" in audit_row
    assert "multisupport_repair_triggered" in audit_row
    audit_v1_1_row = json.loads(
        (
            tmp_path
            / "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1"
            / "predictions.jsonl"
        )
        .read_text(encoding="utf-8")
        .splitlines()[0]
    )
    assert audit_v1_1_row["portfolio_variant_id"] == "portfolio_v2_beam_v1_multisupport_audit_v1_1"
    assert audit_v1_1_row["portfolio_variant_features"] == ["multisupport_audit", "multisupport_audit_null_answer"]
    assert "multisupport_audit_report" in audit_v1_1_row
    portfolio_beam_v2_row = json.loads((tmp_path / "data_research_runtime_portfolio_v2_beam_v2" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert portfolio_beam_v2_row["portfolio_variant_id"] == "portfolio_v2_beam_v2"
    assert portfolio_beam_v2_row["portfolio_variant_features"] == ["beam_fragile_clean_multisupport"]
    assert "beam_required_operation_pass_count" in portfolio_beam_v2_row
    portfolio_beam_v3_row = json.loads((tmp_path / "data_research_runtime_portfolio_v2_beam_v3" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert portfolio_beam_v3_row["portfolio_variant_id"] == "portfolio_v2_beam_v3"
    assert portfolio_beam_v3_row["portfolio_variant_features"] == [
        "beam_fragile_clean_multisupport",
        "beam_clean_multisupport_diagnostic_only",
    ]
    portfolio_beam_v4_row = json.loads((tmp_path / "data_research_runtime_portfolio_v2_beam_v4" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert portfolio_beam_v4_row["portfolio_variant_id"] == "portfolio_v2_beam_v4"
    assert portfolio_beam_v4_row["portfolio_variant_features"] == [
        "beam_fragile_clean_multisupport",
        "beam_clean_multisupport_diagnostic_only",
        "compiler_veto_simple_alternate",
    ]
    variant_row = json.loads((tmp_path / "data_research_runtime_portfolio_v2_e1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert variant_row["portfolio_variant_id"] == "portfolio_v2_e1"
    assert variant_row["portfolio_variant_features"] == ["alternate_self_risk_check"]
    assert "portfolio_variant_guard_flags" in variant_row
    sql_row = json.loads((tmp_path / "data_research_runtime_portfolio_v2_e6" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert sql_row["portfolio_variant_id"] == "portfolio_v2_e6"
    assert "sql_verifier_attempted" in sql_row
    failed_only_row = json.loads((tmp_path / "data_research_runtime_failed_only_repair_v1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert "failed_only_repair_selection" in failed_only_row
    assert failed_only_row["compiler_candidate_count"] == 0
    beam_row = json.loads((tmp_path / "data_research_runtime_beam_repair_v1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert "beam_results" in beam_row
    assert "beam_attempted" in beam_row
    assert beam_row["compiler_candidate_count"] > 0
    step_row = json.loads((tmp_path / "data_research_runtime_step_tools_v1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert step_row["grounding_probe"]
    assert step_row["step_plan"]
    assert step_row["step_outputs_present"] is True
    assert step_row["step_validation_passed"] is True
    step_beam_row = json.loads((tmp_path / "data_research_runtime_portfolio_v2_beam_v2_step_tools_v1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert step_beam_row["portfolio_variant_id"] == "portfolio_v2_beam_v2_step_tools_v1"
    assert step_beam_row["grounding_probe"]
    assert "step_validation_report" in step_beam_row
    consensus_row = json.loads((tmp_path / "data_research_runtime_consensus_v1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert "consensus_results" in consensus_row
    assert "consensus_selected" in consensus_row
    assert consensus_row["compiler_candidate_count"] == 0
    playbook_row = json.loads((tmp_path / "data_research_runtime_playbook_v1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert playbook_row["selected_playbook_ids"]
    assert playbook_row["playbook_context_chars"] > 0
    assert "playbook_obligation_report" in playbook_row


def test_data_baseline_modes_reuse_cache_without_model_calls(tmp_path):
    cache_dir = tmp_path / "baseline_cache"
    cfg = load_config(
        "configs/fake_data_analysis.yaml",
        {
            "output_dir": str(tmp_path / "first"),
            "max_examples": 3,
            "data_baseline_cache_dir": str(cache_dir),
        },
    )
    modes = ["data_strong_prompt", "data_python_tool"]
    first_metrics = run_ablation(create_model(cfg), cfg, modes, tmp_path / "first")
    assert first_metrics["data_python_tool"]["accuracy"] == 1.0

    class FailingModel:
        def invoke(self, prompt):
            raise AssertionError("baseline cache miss unexpectedly invoked model")

    second_metrics = run_ablation(FailingModel(), cfg, modes, tmp_path / "second")
    assert second_metrics == first_metrics
    for mode in modes:
        cache_marker = tmp_path / "second" / mode / "baseline_cache.json"
        assert cache_marker.exists()
        metadata = json.loads(cache_marker.read_text(encoding="utf-8"))
        assert metadata["cache_hit"] is True


def test_frozen_data_research_modes_reuse_cache_without_model_calls(tmp_path):
    cache_dir = tmp_path / "data_mode_cache"
    cfg = load_config(
        "configs/fake_data_analysis.yaml",
        {
            "output_dir": str(tmp_path / "first"),
            "max_examples": 2,
            "data_mode_cache_dir": str(cache_dir),
        },
    )
    modes = ["data_research_runtime", "data_research_runtime_portfolio_v2"]
    first_metrics = run_ablation(create_model(cfg), cfg, modes, tmp_path / "first")
    assert first_metrics["data_research_runtime"]["num_examples"] == 2

    class FailingModel:
        def invoke(self, prompt):
            raise AssertionError("frozen data mode cache miss unexpectedly invoked model")

    second_metrics = run_ablation(FailingModel(), cfg, modes, tmp_path / "second")
    assert second_metrics == first_metrics
    for mode in modes:
        cache_marker = tmp_path / "second" / mode / "data_mode_cache.json"
        assert cache_marker.exists()
        metadata = json.loads(cache_marker.read_text(encoding="utf-8"))
        assert metadata["cache_hit"] is True
        assert metadata["cache_scope"] == "data_mode"


def test_data_baseline_cache_recovers_completed_prior_run(tmp_path):
    recovery_runs = tmp_path / "runs"
    cache_dir = tmp_path / "baseline_cache"
    first_cfg = load_config(
        "configs/fake_data_analysis.yaml",
        {
            "output_dir": str(recovery_runs / "interrupted"),
            "max_examples": 3,
            "disable_data_baseline_cache": True,
        },
    )
    modes = ["data_python_tool"]
    first_metrics = run_ablation(create_model(first_cfg), first_cfg, modes, recovery_runs / "interrupted")
    assert first_metrics["data_python_tool"]["accuracy"] == 1.0
    assert not cache_dir.exists()

    class FailingModel:
        def invoke(self, prompt):
            raise AssertionError("baseline recovery miss unexpectedly invoked model")

    second_cfg = load_config(
        "configs/fake_data_analysis.yaml",
        {
            "output_dir": str(tmp_path / "second"),
            "max_examples": 3,
            "data_baseline_cache_dir": str(cache_dir),
            "data_baseline_recovery_runs_dir": str(recovery_runs),
        },
    )
    second_metrics = run_ablation(FailingModel(), second_cfg, modes, tmp_path / "second")
    assert second_metrics == first_metrics
    cache_marker = tmp_path / "second" / "data_python_tool" / "baseline_cache.json"
    assert cache_marker.exists()
    metadata = json.loads(cache_marker.read_text(encoding="utf-8"))
    assert metadata["cache_hit"] is True


def test_data_ablation_refuses_to_append_existing_mode_outputs(tmp_path):
    cfg = load_config(
        "configs/fake_data_analysis.yaml",
        {
            "output_dir": str(tmp_path),
            "max_examples": 1,
            "disable_data_baseline_cache": True,
        },
    )
    mode_dir = tmp_path / "data_research_runtime"
    mode_dir.mkdir(parents=True)
    (mode_dir / "predictions.jsonl").write_text("{}\n", encoding="utf-8")
    with pytest.raises(FileExistsError):
        run_ablation(create_model(cfg), cfg, ["data_research_runtime"], tmp_path)
