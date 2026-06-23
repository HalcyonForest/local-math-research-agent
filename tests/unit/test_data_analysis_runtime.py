from __future__ import annotations

from pathlib import Path
import json

from langgraph_math_research_agent.data_analysis.artifacts import build_artifact_context, build_dataset_artifacts
from langgraph_math_research_agent.data_analysis.code_runner import extract_python_code, run_python_code
from langgraph_math_research_agent.data_analysis.datasets import DataAnalysisExample, load_data_analysis_dataset
from langgraph_math_research_agent.data_analysis.expert_cards import build_expert_card_context, retrieve_expert_cards
from langgraph_math_research_agent.data_analysis.runtime import (
    PortfolioVariantConfig,
    _beam_candidate_has_required_operation,
    _beam_code_schema_grounding_issues,
    _beam_required_operation_reason,
    _beam_schema_grounding_contract,
    _canonicalize_beam_code_columns,
    _correlated_verification_risk,
    _extract_beam_candidate_codes,
    _extract_json_field,
    _fragile_clean_multisupport_reason,
    _select_beam_answer,
    _portfolio_variant_config,
    _run_sql_verifier_for_portfolio_selection,
    _select_consensus_answer,
    _select_failed_only_repair_answer,
    _select_portfolio_answer,
    _should_run_beam_candidates,
    _should_run_consensus_candidates,
    _should_run_failed_only_repair,
    _should_repair_primary,
    infer_expected_answer_type,
    normalize_data_final_answer,
    prediction_from_data_state,
    run_data_example,
)
from langgraph_math_research_agent.data_analysis.scoring import score_data_prediction
from langgraph_math_research_agent.config import HarnessConfig
from langgraph_math_research_agent.models.fake import FakeModelAdapter


FIXTURE = Path("tests/fixtures/data_analysis/tasks.jsonl")


def test_load_data_analysis_dataset_resolves_csv_files():
    examples = load_data_analysis_dataset(FIXTURE, max_examples=1)
    assert examples[0].id == "da_tiny_1"
    assert examples[0].data_files[0].name == "orders.csv"
    assert examples[0].data_files[0].exists()


def test_data_artifacts_include_schema_and_stats():
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    artifacts = build_dataset_artifacts(example.data_files)
    assert {artifact["artifact_type"] for artifact in artifacts} == {"DatasetSchemaArtifact", "ColumnStatsArtifact"}
    context = build_artifact_context(artifacts)
    assert "orders.csv" in context
    assert "revenue" in context


def test_extract_and_run_python_code_for_data_answer():
    text = "```python\nprint('Final answer:', 42)\n```"
    code = extract_python_code(text)
    assert code and "Final answer" in code
    result = run_python_code(code)
    assert result["status"] == "passed"
    assert result["answer"] == "42"


def test_json_fence_is_not_executed_as_python():
    text = '```json\n{"python_code": "print(\\"Final answer:\\", 42)", "verification_code": "print(\\"Final answer:\\", 42)"}\n```'
    assert extract_python_code(text) is None
    assert _extract_json_field(text, "python_code") == 'print("Final answer:", 42)'
    assert _extract_json_field(text, "verification_code") == 'print("Final answer:", 42)'


def test_loader_accepts_external_aliases(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("x\n1\n", encoding="utf-8")
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(
        '{"id":"x1","instruction":"Sum x","gold":"1","csv_files":["data.csv"],"extra":"kept"}\n',
        encoding="utf-8",
    )
    example = load_data_analysis_dataset(manifest)[0]
    assert example.question == "Sum x"
    assert example.target == "1"
    assert example.data_files == [csv_path.resolve()]
    assert example.metadata["extra"] == "kept"


def test_loader_flattens_nested_metadata_type(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("x\n1\n", encoding="utf-8")
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(
        json.dumps(
            {
                "id": "x1",
                "question": "Question wording without type signal",
                "target": "True",
                "data_files": ["data.csv"],
                "metadata": {"type": "boolean", "split": "unit"},
            }
        )
        + "\n",
        encoding="utf-8",
    )
    example = load_data_analysis_dataset(manifest)[0]
    assert example.metadata["type"] == "boolean"
    assert example.metadata["raw_metadata"]["split"] == "unit"
    assert infer_expected_answer_type(example.question, example.metadata) == "boolean"


def test_data_scoring_handles_numeric_strings_and_percentages():
    assert score_data_prediction("1,000.0000001", "1000")["is_correct"]
    assert score_data_prediction("12.5%", "0.125")["is_correct"]
    assert score_data_prediction("Enterprise", "enterprise")["is_correct"]
    assert score_data_prediction("Yes", "True")["is_correct"]
    assert score_data_prediction("No", "False")["is_correct"]
    assert score_data_prediction("1882-09-23 00:00:00+00:00", "1882-09-23")["is_correct"]
    assert score_data_prediction("1934-02-09T00:00:00Z", "1934-02-09")["is_correct"]
    assert score_data_prediction("32.30542018038331", "32.31")["is_correct"]
    assert score_data_prediction("2.7366808000000002", "2.74")["is_correct"]
    assert not score_data_prediction("NaN", "NaN")["is_correct"]
    assert not score_data_prediction("Infinity", "Infinity")["is_correct"]


def test_data_answer_type_inference_and_boolean_validation():
    assert infer_expected_answer_type("Is the city with the most billionaires in the United States?", {}) == "boolean"
    assert infer_expected_answer_type("Question with external metadata", {"type": "boolean"}) == "boolean"
    assert infer_expected_answer_type("What's the rank of the wealthiest non-self-made billionaire?", {}) == "number"
    assert normalize_data_final_answer("Is this true?", "Yes", "boolean")["answer"] == "True"
    invalid = normalize_data_final_answer("Is this true?", "New York", "boolean")
    assert invalid["valid"] is False
    assert invalid["mismatch_reason"] == "answer_type_mismatch"
    assert normalize_data_final_answer("What is the body complexity?", "['Very thin']", "category")["answer"] == "Very thin"


def test_repair_trigger_policy_is_targeted():
    valid = {"valid": True, "mismatch_reason": None}
    mismatch = {"valid": False, "mismatch_reason": "answer_type_mismatch"}
    assert _should_repair_primary({"status": "passed"}, valid) is False
    assert _should_repair_primary({"status": "failed"}, valid) is True
    assert _should_repair_primary({"status": "timeout"}, valid) is True
    assert _should_repair_primary({"status": "no_code"}, valid) is True
    assert _should_repair_primary({"status": "passed"}, mismatch) is True


def test_correlated_verification_risk_demotes_identical_fragile_grounding():
    primary = "import pandas as pd\ndf=pd.read_csv('x.csv')\nprint('Final answer:', df['city'].value_counts().idxmax())"
    verification = "import pandas as pd\ndf=pd.read_csv('x.csv')\nprint('Final answer:', df['city'].value_counts().idxmax())"
    assert _correlated_verification_risk("What is the most common city?", primary, verification, "category") is True


def test_expert_card_retrieval_is_compact_and_controlled():
    relevant = retrieve_expert_cards("What is the average gross annual salary?", control="relevant", max_cards=2)
    assert relevant["control"] == "relevant"
    assert "da_validate_denominator" in [card["card_id"] for card in relevant["cards"]]
    context = build_expert_card_context(relevant["cards"], max_chars=450)
    assert "EXPERT PROCEDURE CARDS" in context
    assert len(context) <= 450

    random_a = retrieve_expert_cards("What is the average gross annual salary?", control="random", max_cards=2)
    random_b = retrieve_expert_cards("What is the average gross annual salary?", control="random", max_cards=2)
    assert random_a["cards"] == random_b["cards"]
    assert random_a["control"] == "random"

    wrong = retrieve_expert_cards("What is the average gross annual salary?", control="wrong_domain", max_cards=2)
    assert wrong["control"] == "wrong_domain"
    assert all(card["domain"] != "data_analysis" for card in wrong["cards"])


def test_data_research_runtime_emits_research_artifacts_and_verification():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_research_runtime", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["analysis_plan_present"] is True
    assert prediction["research_artifact_count"] >= 5
    assert prediction["verification_artifact_count"] == 1
    assert prediction["independent_verification_passed"] is True
    assert prediction["evidence_selection_basis"] == "primary_and_independent_verification_agree"
    assert prediction["evidence_tier"] == "multi_support"


def test_data_research_runtime_expert_cards_emits_card_context():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_research_runtime_expert_cards", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["analysis_plan_present"] is True
    assert prediction["expert_card_control"] == "relevant"
    assert prediction["expert_card_count"] > 0
    assert prediction["expert_context_chars"] > 0
    assert "EXPERT PROCEDURE CARDS" in state["expert_card_context"]
    assert prediction["evidence_tier"] == "multi_support"
    assert all(example.target not in call for call in model.calls)


def test_data_research_runtime_playbook_emits_context_and_obligations():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_research_runtime_playbook_v1", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["analysis_plan_present"] is True
    assert prediction["playbook_control"] == "relevant"
    assert prediction["selected_playbook_ids"]
    assert prediction["playbook_context_chars"] > 0
    assert "DATA ANALYSIS PLAYBOOKS" in state["playbook_context"]
    assert "playbook_obligation_report" in prediction
    assert prediction["evidence_tier"] in {"finite_support", "multi_support"}
    assert all(example.target not in call for call in model.calls)


def test_data_bare_uses_no_tools_or_research_runtime_artifacts():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_bare", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["llm_calls"] == 1
    assert prediction["tool_calls"] == 0
    assert prediction["analysis_plan_present"] is False
    assert prediction["research_artifact_count"] == 0
    assert prediction["verification_artifact_count"] == 0
    assert prediction["compiler_candidate_count"] == 0
    assert prediction["evidence_selection_basis"] == "llm_only"
    assert prediction["evidence_tier"] == "unverified"
    assert "DATASET ARTIFACTS" not in model.calls[0]


def test_data_raw_with_data_uses_artifacts_but_no_tools_or_research_runtime():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_raw_with_data", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["llm_calls"] == 1
    assert prediction["tool_calls"] == 0
    assert prediction["analysis_plan_present"] is False
    assert prediction["research_artifact_count"] == 0
    assert prediction["verification_artifact_count"] == 0
    assert prediction["compiler_candidate_count"] == 0
    assert prediction["evidence_selection_basis"] == "llm_only"
    assert prediction["evidence_tier"] == "unverified"
    assert "DATA ARTIFACTS" in model.calls[0]


def test_data_python_tool_does_not_emit_research_runtime_artifacts():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_python_tool", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["analysis_plan_present"] is False
    assert prediction["research_artifact_count"] == 0
    assert prediction["verification_artifact_count"] == 0
    assert prediction["evidence_selection_basis"] == "executed_primary_code"


def test_research_runtime_uses_independent_verification_override():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter(
        responses=[
            "```python\nprint('Final answer:', 999)\n```",
            "```python\nimport pandas as pd\norders = pd.read_csv('orders.csv')\nprint('Final answer:', int(orders['revenue'].sum()))\n```",
        ]
    )
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_research_runtime", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["final_answer"] == "840"
    assert prediction["is_correct"] is True
    assert prediction["evidence_selection_basis"] == "independent_verification_override"
    assert prediction["rejected_evidence_ids"] == ["analysis_result:primary"]


def test_research_runtime_does_not_multi_support_wrong_type_boolean_answer(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("city,country\nNew York,United States\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="bool_wrong_type",
        question="Is the city with the most billionaires in the United States?",
        target="True",
        data_files=[csv_path],
        metadata={"type": "boolean"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter(
        responses=[
            "```python\nprint('Final answer:', 'New York')\n```",
            "```python\nprint('Final answer:', 'New York')\n```",
        ]
    )
    state = run_data_example("data_research_runtime", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["expected_answer_type"] == "boolean"
    assert prediction["answer_type_mismatch"] is True
    assert prediction["evidence_tier"] == "unverified"
    assert prediction["is_verified"] is False
    assert prediction["evidence_selection_basis"] == "answer_type_mismatch"
    assert "answer_type_mismatch" in prediction["evidence_reports"][0]["failed_checks"]


def test_research_runtime_prefers_boolean_valid_verification_over_wrong_type_primary(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("city,country\nNew York,United States\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="bool_verification_override",
        question="Is the city with the most billionaires in the United States?",
        target="True",
        data_files=[csv_path],
        metadata={"type": "boolean"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter(
        responses=[
            "```python\nprint('Final answer:', 'New York')\n```",
            "I cannot repair this.",
            "```python\nprint('Final answer:', True)\n```",
        ]
    )
    state = run_data_example("data_research_runtime", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["final_answer"] == "True"
    assert prediction["is_correct"] is True
    assert prediction["evidence_tier"] == "finite_support"
    assert prediction["evidence_selection_basis"] == "independent_verification_override"
    assert prediction["rejected_evidence_ids"] == ["analysis_result:primary"]


def test_research_runtime_repair_fixes_failed_primary_code(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("x\n1\n2\n3\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="repair_failed_code",
        question="What is the total x?",
        target="6",
        data_files=[csv_path],
        metadata={"type": "number"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter(
        responses=[
            "```python\nraise RuntimeError('bad')\n```",
            "```python\nimport pandas as pd\ndf = pd.read_csv('data.csv')\nprint('Final answer:', int(df['x'].sum()))\n```",
            "```python\nimport pandas as pd\ndf = pd.read_csv('data.csv')\nprint('Final answer:', int(df['x'].sum()))\n```",
        ]
    )
    state = run_data_example("data_research_runtime", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["repair_attempted"] is True
    assert prediction["repair_success"] is True
    assert prediction["final_answer"] == "6"
    assert prediction["is_correct"] is True


def test_failed_only_mode_does_not_run_simple_alternate_for_clean_multi_support():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_research_runtime_failed_only_repair_v1", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["evidence_selection_basis"] == "primary_and_independent_verification_agree"
    assert prediction["evidence_tier"] == "multi_support"
    assert prediction["simple_alternate_attempted"] is False
    assert prediction["failed_only_repair_attempted"] is False
    assert prediction["failed_only_repair_basis"] == "failed_only_simple_repair_abstained"
    assert prediction["compiler_candidate_count"] == 0


def test_failed_only_mode_selects_simple_alternate_after_failed_runtime(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("x\n1\n2\n3\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="failed_only_fix",
        question="What is the total x?",
        target="6",
        data_files=[csv_path],
        metadata={"type": "number"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter(
        responses=[
            "```python\nraise RuntimeError('bad')\n```",
            "I cannot repair this.",
            "I cannot verify this.",
            "```python\nimport pandas as pd\ndf = pd.read_csv('data.csv')\nprint('Final answer:', int(df['x'].sum()))\n```",
        ]
    )
    state = run_data_example("data_research_runtime_failed_only_repair_v1", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["simple_alternate_attempted"] is True
    assert prediction["simple_alternate_execution_passed"] is True
    assert prediction["failed_only_repair_selected"] is True
    assert prediction["evidence_selection_basis"] == "failed_only_simple_repair"
    assert prediction["final_answer"] == "6"
    assert prediction["is_correct"] is True
    assert all("target_answer" not in call.lower() for call in model.calls)
    assert all("target answer:" not in call.lower() for call in model.calls)
    assert all("normalized_target" not in call.lower() for call in model.calls)


def test_failed_only_mode_abstains_on_wrong_answer_type(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("city,country\nNew York,United States\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="failed_only_wrong_type",
        question="Is the top city in the United States?",
        target="True",
        data_files=[csv_path],
        metadata={"type": "boolean"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter(
        responses=[
            "```python\nraise RuntimeError('bad')\n```",
            "I cannot repair this.",
            "I cannot verify this.",
            "```python\nprint('Final answer:', 'New York')\n```",
        ]
    )
    state = run_data_example("data_research_runtime_failed_only_repair_v1", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["simple_alternate_attempted"] is True
    assert prediction["failed_only_repair_attempted"] is True
    assert prediction["failed_only_repair_selected"] is False
    assert prediction["failed_only_repair_basis"] == "failed_only_simple_repair_abstained"
    assert prediction["evidence_selection_basis"] == "llm_or_failed_code"
    assert prediction["final_answer"] is None


def test_failed_only_selector_policy_is_target_free_and_conservative():
    assert _should_run_failed_only_repair(execution={"status": "passed"}, evidence_basis="primary_and_independent_verification_agree", final_answer="1") is False
    assert _should_run_failed_only_repair(execution={"status": "failed"}, evidence_basis="executed_primary_code", final_answer="1") is True
    selection = _select_failed_only_repair_answer(
        question="What is the total?",
        expected_answer_type="number",
        runtime_answer="1",
        runtime_basis="primary_and_independent_verification_agree",
        runtime_tier="multi_support",
        selected_evidence_ids=["analysis_result:primary"],
        rejected_evidence_ids=[],
        simple_alternate_result={"status": "passed", "answer": "2"},
    )
    assert selection["selected"] is False
    assert selection["basis"] == "failed_only_simple_repair_abstained"


def test_data_prompts_do_not_include_hidden_target_answer():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    assert example.target == "840"
    run_data_example("data_research_runtime", model, cfg, example)
    assert model.calls
    assert all("840" not in call for call in model.calls)


def test_portfolio_selector_chooses_compiler_on_answer_type_mismatch():
    selection = _select_portfolio_answer(
        question="Is the city with the most billionaires in the United States?",
        expected_answer_type="boolean",
        runtime_answer="New York",
        runtime_basis="answer_type_mismatch",
        runtime_tier="unverified",
        selected_evidence_ids=[],
        rejected_evidence_ids=["analysis_result:primary"],
        compiler_selection={"selected": True, "answer": "True"},
        simple_alternate_result={"status": "not_run", "answer": None},
        semantic_risk_report={"flags": ["answer_type_mismatch"], "critical": True, "fragile_question": True},
    )
    assert selection["overrode"] is True
    assert selection["selected_source"] == "compiler"
    assert selection["selected_answer"] == "True"
    assert selection["selection_basis"] == "portfolio_compiler_type_repair"


def test_portfolio_selector_keeps_clean_multi_support():
    selection = _select_portfolio_answer(
        question="What is the total revenue?",
        expected_answer_type="number",
        runtime_answer="840",
        runtime_basis="primary_and_independent_verification_agree",
        runtime_tier="multi_support",
        selected_evidence_ids=["analysis_result:primary", "verification:independent_query"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": True, "answer": "999"},
        simple_alternate_result={"status": "passed", "answer": "999"},
        semantic_risk_report={"flags": [], "critical": False, "fragile_question": False},
    )
    assert selection["overrode"] is False
    assert selection["selected_source"] == "runtime"
    assert selection["selected_answer"] == "840"


def test_portfolio_selector_does_not_count_same_answer_as_override():
    selection = _select_portfolio_answer(
        question="Which neighbourhood has the most listings?",
        expected_answer_type="category",
        runtime_answer="Greater London, England, United Kingdom",
        runtime_basis="correlated_verification_agreement",
        runtime_tier="finite_support",
        selected_evidence_ids=["analysis_result:primary"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": True, "answer": "Greater London, England, United Kingdom"},
        simple_alternate_result={"status": "passed", "answer": "Greater London, England, United Kingdom"},
        semantic_risk_report={"flags": ["correlated_verification"], "critical": False, "fragile_question": True},
    )
    assert selection["overrode"] is False
    assert selection["selected_source"] == "runtime"


def test_portfolio_selector_does_not_trust_compiler_when_simple_agrees_with_runtime():
    selection = _select_portfolio_answer(
        question="Is the age of the reviewers above 50 years on average?",
        expected_answer_type="boolean",
        runtime_answer="False",
        runtime_basis="correlated_verification_agreement",
        runtime_tier="finite_support",
        selected_evidence_ids=["analysis_result:primary"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": True, "answer": "True"},
        simple_alternate_result={"status": "passed", "answer": "False"},
        semantic_risk_report={"flags": ["correlated_verification"], "critical": False, "fragile_question": True},
    )
    assert selection["overrode"] is False
    assert selection["selected_answer"] == "False"


def test_portfolio_selector_allows_precision_upgrade_for_rounded_mean():
    selection = _select_portfolio_answer(
        question="What is the average age of the reviewers?",
        expected_answer_type="number",
        runtime_answer="43.2",
        runtime_basis="correlated_verification_agreement",
        runtime_tier="finite_support",
        selected_evidence_ids=["analysis_result:primary"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": True, "answer": "43.198543813335604"},
        simple_alternate_result={"status": "passed", "answer": "43.2"},
        semantic_risk_report={"flags": ["correlated_verification", "rounded_mean"], "critical": True, "fragile_question": True},
    )
    assert selection["overrode"] is True
    assert selection["selected_answer"] == "43.198543813335604"


def test_portfolio_selector_uses_simple_alternate_when_runtime_failed():
    selection = _select_portfolio_answer(
        question="How many unique states are represented in the dataset?",
        expected_answer_type="number",
        runtime_answer=None,
        runtime_basis="llm_or_failed_code",
        runtime_tier="unverified",
        selected_evidence_ids=[],
        rejected_evidence_ids=[],
        compiler_selection={"selected": False, "answer": None},
        simple_alternate_result={"status": "passed", "answer": "53"},
        semantic_risk_report={"flags": ["verification_failed_on_fragile_question"], "critical": False, "fragile_question": True},
    )
    assert selection["overrode"] is True
    assert selection["selected_source"] == "simple_alternate"
    assert selection["selected_answer"] == "53"
    assert selection["selection_basis"] == "portfolio_simple_failed_runtime_repair"


def test_portfolio_e1_blocks_risky_simple_alternate_override():
    artifacts = [
        {
            "artifact_type": "ColumnStatsArtifact",
            "stats": {"borough": {"type": "categorical", "examples": ["BROOKLYN", "QUEENS"]}},
        }
    ]
    selection = _select_portfolio_answer(
        question="Are there any complaints in Brooklyn?",
        expected_answer_type="boolean",
        runtime_answer="False",
        runtime_basis="correlated_verification_agreement",
        runtime_tier="finite_support",
        selected_evidence_ids=["analysis_result:primary"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": False, "answer": None},
        simple_alternate_result={"status": "passed", "answer": "True"},
        simple_alternate_code='print(df[df["borough"] == "Brooklyn"].shape[0] > 0)',
        semantic_risk_report={"flags": ["case_sensitive_categorical_match"], "critical": True, "fragile_question": True},
        portfolio_variant_config=PortfolioVariantConfig("portfolio_v2_e1", alternate_self_risk_check=True),
        data_artifacts=artifacts,
    )
    assert selection["overrode"] is False
    assert selection["selected_source"] == "runtime"
    assert "alternate_case_sensitive_categorical_match" in selection["guard_flags"]


def test_portfolio_beam_v4_compiler_veto_blocks_simple_alternate_override():
    base_selection = _select_portfolio_answer(
        question="Are all roller coasters in the dataset designed by 'Werner Stengel' removed?",
        expected_answer_type="boolean",
        runtime_answer="False",
        runtime_basis="correlated_verification_agreement",
        runtime_tier="finite_support",
        selected_evidence_ids=["analysis_result:primary"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": True, "answer": "False"},
        simple_alternate_result={"status": "passed", "answer": "True"},
        semantic_risk_report={"flags": ["boolean_intermediate_answer"], "critical": True, "fragile_question": True},
    )
    assert base_selection["overrode"] is True
    assert base_selection["selected_answer"] == "True"
    assert base_selection["selection_basis"] == "portfolio_simple_semantic_repair"

    guarded_selection = _select_portfolio_answer(
        question="Are all roller coasters in the dataset designed by 'Werner Stengel' removed?",
        expected_answer_type="boolean",
        runtime_answer="False",
        runtime_basis="correlated_verification_agreement",
        runtime_tier="finite_support",
        selected_evidence_ids=["analysis_result:primary"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": True, "answer": "False"},
        simple_alternate_result={"status": "passed", "answer": "True"},
        semantic_risk_report={"flags": ["boolean_intermediate_answer"], "critical": True, "fragile_question": True},
        portfolio_variant_config=PortfolioVariantConfig("portfolio_v2_beam_v4", compiler_veto_simple_alternate=True),
    )
    assert guarded_selection["overrode"] is False
    assert guarded_selection["selected_answer"] == "False"
    assert guarded_selection["abstained_reason"] == "compiler_veto_simple_alternate"
    assert guarded_selection["guard_flags"] == ["compiler_veto_simple_alternate"]


def test_portfolio_e4_mode_only_enables_polarity_feature():
    config = _portfolio_variant_config("data_research_runtime_portfolio_v2_e4")
    assert config.negation_polarity_check is True
    assert config.enabled_features == ["negation_polarity_check"]


def test_portfolio_e6_sql_verifier_runs_only_for_compiler_override(tmp_path):
    csv_path = tmp_path / "sales.csv"
    csv_path.write_text("region,revenue\nA,10\nB,20\n", encoding="utf-8")
    candidate = {
        "candidate_id": "compiler:sales:sum:revenue",
        "intent": "sum",
        "file_path": str(csv_path),
        "target_column": "revenue",
        "groupby_column": None,
        "aggregation": None,
        "filters": [],
        "grounding": {},
    }
    result = _run_sql_verifier_for_portfolio_selection(
        selected_answer="30",
        expected_answer_type="number",
        data_files=[csv_path],
        compiler_candidates=[candidate],
        compiler_results=[{"candidate_id": candidate["candidate_id"], "status": "passed", "answer": "30"}],
        compiler_selection={"selected_candidate_ids": [candidate["candidate_id"]]},
    )
    assert result["attempted"] is True
    assert result["status"] == "agreed"
    assert result["answer"] == "30"
    assert result["agrees_with_selected"] is True

    no_candidate = _run_sql_verifier_for_portfolio_selection(
        selected_answer="30",
        expected_answer_type="number",
        data_files=[csv_path],
        compiler_candidates=[],
        compiler_results=[],
        compiler_selection={"selected_candidate_ids": []},
    )
    assert no_candidate["attempted"] is False
    assert no_candidate["status"] == "not_expressible"


def test_each_portfolio_micro_mode_activates_one_feature():
    expected = {
        "data_research_runtime_portfolio_v2_e1": "alternate_self_risk_check",
        "data_research_runtime_portfolio_v2_e2": "compiler_conflict_margin",
        "data_research_runtime_portfolio_v2_e3": "boolean_forced_compiler",
        "data_research_runtime_portfolio_v2_e4": "negation_polarity_check",
        "data_research_runtime_portfolio_v2_e5": "mean_denominator_guard",
        "data_research_runtime_portfolio_v2_e6": "sql_dual_verifier",
    }
    for mode, feature in expected.items():
        config = _portfolio_variant_config(mode)
        assert config.enabled_features == [feature]


def test_portfolio_mode_does_not_inject_target_or_compiler_artifacts():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_research_runtime_portfolio_v1", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["compiler_candidate_count"] > 0
    assert prediction["portfolio_selected_source"] in {"runtime", "simple_alternate", "compiler", "compiler_simple_agree"}
    assert all(example.target not in call for call in model.calls)
    assert all("CompilerCandidateArtifact" not in call for call in model.calls)


def test_consensus_mode_does_not_run_for_clean_multi_support():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_research_runtime_consensus_v1", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["evidence_selection_basis"] == "primary_and_independent_verification_agree"
    assert prediction["evidence_tier"] == "multi_support"
    assert prediction["consensus_attempted"] is False
    assert prediction["consensus_candidate_count"] == 0
    assert prediction["consensus_selection_basis"] == "primary_and_independent_verification_agree"
    assert len(model.calls) == 2


def test_consensus_mode_selects_agreeing_candidates_after_failed_runtime(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("x\n1\n2\n3\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="consensus_fix",
        question="What is the total x?",
        target="6",
        data_files=[csv_path],
        metadata={"type": "number"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter(
        responses=[
            "```python\nraise RuntimeError('bad')\n```",
            "I cannot repair this.",
            "I cannot verify this.",
            "```python\nimport pandas as pd\ndf = pd.read_csv('data.csv')\nprint('Final answer:', int(df['x'].sum()))\n```",
            "```python\nimport pandas as pd\ndf = pd.read_csv('data.csv')\nprint('Final answer:', df['x'].sum())\n```",
        ]
    )
    state = run_data_example("data_research_runtime_consensus_v1", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["consensus_attempted"] is True
    assert prediction["consensus_candidate_count"] == 2
    assert prediction["consensus_execution_success_count"] == 2
    assert prediction["consensus_selected"] is True
    assert prediction["consensus_overrode"] is True
    assert prediction["evidence_selection_basis"] == "consensus_candidates_agree"
    assert prediction["final_answer"] == "6"
    assert prediction["is_correct"] is True
    assert all("target_answer" not in call.lower() for call in model.calls)
    assert all("target answer:" not in call.lower() for call in model.calls)
    assert all("normalized_target" not in call.lower() for call in model.calls)


def test_consensus_selector_policy_is_conservative_and_target_free():
    assert _should_run_consensus_candidates(
        execution={"status": "passed"},
        verification={"status": "passed"},
        evidence_basis="primary_and_independent_verification_agree",
        evidence_tier="multi_support",
        final_answer="6",
        semantic_risk_report={"critical": False, "fragile_question": False, "flags": []},
    ) == (False, "clean_multi_support")
    selection = _select_consensus_answer(
        question="What is the total?",
        expected_answer_type="number",
        runtime_answer="1",
        runtime_basis="correlated_verification_agreement",
        runtime_tier="finite_support",
        selected_evidence_ids=["analysis_result:primary"],
        rejected_evidence_ids=[],
        consensus_results=[
            {"candidate_id": "consensus:candidate_1", "status": "passed", "answer": "2", "valid": True},
            {"candidate_id": "consensus:candidate_2", "status": "passed", "answer": "3", "valid": True},
        ],
        semantic_risk_report={"critical": False, "fragile_question": True, "flags": ["correlated_verification"]},
        attempted=True,
        trigger_reason="risky_evidence_basis:correlated_verification_agreement",
    )
    assert selection["selected"] is False
    assert selection["selected_answer"] == "1"
    selection = _select_consensus_answer(
        question="What is the total?",
        expected_answer_type="number",
        runtime_answer="1",
        runtime_basis="correlated_verification_agreement",
        runtime_tier="finite_support",
        selected_evidence_ids=["analysis_result:primary"],
        rejected_evidence_ids=[],
        consensus_results=[
            {"candidate_id": "consensus:candidate_1", "status": "passed", "answer": "2", "valid": True},
            {"candidate_id": "consensus:candidate_2", "status": "passed", "answer": "2.0", "valid": True},
        ],
        semantic_risk_report={"critical": False, "fragile_question": True, "flags": ["correlated_verification"]},
        attempted=True,
        trigger_reason="risky_evidence_basis:correlated_verification_agreement",
    )
    assert selection["selected"] is True
    assert selection["overrode"] is True
    assert selection["selection_basis"] == "consensus_candidates_agree"


def test_beam_candidate_parser_accepts_json_and_fenced_fallback():
    payload = json.dumps(
        {
            "candidates": [
                {"candidate_id": "beam_1", "strategy": "sum", "python_code": "print('Final answer:', 6)"},
                {"candidate_id": "beam_2", "strategy": "alt", "python_code": "print('Final answer:', 6.0)"},
            ]
        }
    )
    parsed = _extract_beam_candidate_codes(payload, beam_width=3)
    assert [item["candidate_id"] for item in parsed] == ["beam_1", "beam_2"]
    assert parsed[0]["python_code"] == "print('Final answer:', 6)"

    fenced = "```python\nprint('Final answer:', 1)\n```\n```python\nprint('Final answer:', 2)\n```"
    parsed = _extract_beam_candidate_codes(fenced, beam_width=1)
    assert len(parsed) == 1
    assert parsed[0]["python_code"] == "print('Final answer:', 1)"


def test_beam_candidate_parser_recovers_qwen_almost_json():
    text = (
        '{"candidates":[{"candidate_id":"beam_1","strategy":"direct","python_code":"'
        "import pandas as pd\\nprint(f\\\"Final answer: {6}\\\")"
        '"},{"candidate_id":"beam_2","strategy\\":\\"alt\\","python_code":"'
        "print(f\\\"Final answer: {6.0}\\\")"
        '"}]'
    )
    parsed = _extract_beam_candidate_codes(text, beam_width=3)
    assert len(parsed) == 2
    assert parsed[0]["candidate_id"] == "beam_1"
    assert "Final answer" in parsed[0]["python_code"]
    assert parsed[1]["candidate_id"] == "beam_2"
    assert parsed[1]["python_code"] == 'print(f"Final answer: {6.0}")'


def test_beam_schema_grounding_contract_and_guard(tmp_path):
    csv_path = tmp_path / "players.csv"
    csv_path.write_text("Overall,Potential,Club\n80,85,A\n90,88,B\n", encoding="utf-8")
    artifacts = build_dataset_artifacts([csv_path])

    contract = _beam_schema_grounding_contract(artifacts)
    assert "`Overall`" in contract
    assert "`Potential`" in contract
    assert "Exact columns" in contract
    assert "unknown dataframe columns" not in contract.lower()
    assert "Grounding rule" in contract

    good_code = "import pandas as pd\ndf = pd.read_csv('players.csv')\nprint(df['Overall'].max())"
    bad_code = "import pandas as pd\ndf = pd.read_csv('players.csv')\nprint(df['overall_score'].max())"
    bad_method_code = "import pandas as pd\ndf = pd.read_csv('players.csv')\nprint(df.groupby('club_name').size().max())"

    assert _beam_code_schema_grounding_issues(good_code, artifacts) == []
    assert _beam_code_schema_grounding_issues(bad_code, artifacts) == ["overall_score"]
    assert _beam_code_schema_grounding_issues(bad_method_code, artifacts) == ["club_name"]


def test_beam_schema_grounding_canonicalizes_unique_gx_column_aliases(tmp_path):
    csv_path = tmp_path / "players.csv"
    csv_path.write_text("Overall<gx:number>,Potential<gx:number>,Preferred Foot<gx:category>\n80,85,Left\n90,88,Right\n", encoding="utf-8")
    artifacts = build_dataset_artifacts([csv_path])
    code = (
        "import pandas as pd\n"
        "df = pd.read_csv('players.csv')\n"
        "mask = df['Overall'] > df['Potential']\n"
        "print('Final answer:', bool(mask.any()))\n"
    )

    rewritten, rewrites = _canonicalize_beam_code_columns(code, artifacts)

    assert {"from": "Overall", "to": "Overall<gx:number>"} in rewrites
    assert {"from": "Potential", "to": "Potential<gx:number>"} in rewrites
    assert "df['Overall<gx:number>']" in rewritten
    assert "df['Potential<gx:number>']" in rewritten
    assert _beam_code_schema_grounding_issues(rewritten, artifacts) == []


def test_beam_schema_grounding_canonicalizes_derived_dataframe_aliases(tmp_path):
    csv_path = tmp_path / "players.csv"
    csv_path.write_text(
        "Overall<gx:number>,Potential<gx:number>,Nationality<gx:category>,Preferred Foot<gx:category>\n"
        "80,85,France,Left\n"
        "90,88,Brazil,Right\n",
        encoding="utf-8",
    )
    artifacts = build_dataset_artifacts([csv_path])
    code = (
        "import pandas as pd\n"
        "df = pd.read_csv('players.csv')\n"
        "valid_mask = df['Overall'].notna() & df['Potential'].notna()\n"
        "calc_df = df[valid_mask]\n"
        "has_greater = (calc_df['Overall'] > calc_df['Potential']).any()\n"
        "france_data = df[df['Nationality'] == 'France'].copy()\n"
        "avg_overall = france_data['Overall'].mean()\n"
        "left_footers = df[df['Preferred Foot'] == 'Left']['Nationality'].tolist()\n"
        "result_df = df.groupby('Preferred Foot').size().reset_index(name='count')\n"
        "winner = result_df.loc[result_df['count'].idxmax(), 'Preferred Foot']\n"
        "print('Final answer:', has_greater, avg_overall, left_footers, winner)\n"
    )

    rewritten, rewrites = _canonicalize_beam_code_columns(code, artifacts)

    assert {"from": "Overall", "to": "Overall<gx:number>"} in rewrites
    assert {"from": "Potential", "to": "Potential<gx:number>"} in rewrites
    assert {"from": "Nationality", "to": "Nationality<gx:category>"} in rewrites
    assert {"from": "Preferred Foot", "to": "Preferred Foot<gx:category>"} in rewrites
    assert "calc_df['Overall<gx:number>']" in rewritten
    assert "france_data['Overall<gx:number>']" in rewritten
    assert "['Nationality<gx:category>'].tolist()" in rewritten
    assert "groupby('Preferred Foot<gx:category>')" in rewritten
    assert "'Preferred Foot<gx:category>']" in rewritten


def test_beam_trigger_skips_clean_multi_support_and_triggers_risky_cases():
    assert _should_run_beam_candidates(
        execution={"status": "passed"},
        verification={"status": "passed"},
        evidence_basis="primary_and_independent_verification_agree",
        evidence_tier="multi_support",
        final_answer="6",
        semantic_risk_report={"critical": False, "fragile_question": False, "flags": []},
        compiler_selection={"selected": True, "answer": "7"},
    ) == (False, "clean_multi_support")
    run, reason = _should_run_beam_candidates(
        execution={"status": "passed"},
        verification={"status": "passed"},
        evidence_basis="correlated_verification_agreement",
        evidence_tier="finite_support",
        final_answer="5",
        semantic_risk_report={"critical": False, "fragile_question": True, "flags": ["correlated_verification"]},
        compiler_selection={"selected": False, "answer": None},
    )
    assert run is True
    assert reason == "risky_evidence_basis:correlated_verification_agreement"


def test_beam_v2_fragile_clean_multisupport_trigger_and_operation_guard():
    run, reason = _should_run_beam_candidates(
        question="How many unique clubs are represented?",
        expected_answer_type="number",
        execution={"status": "passed"},
        verification={"status": "passed"},
        evidence_basis="primary_and_independent_verification_agree",
        evidence_tier="multi_support",
        final_answer="684",
        semantic_risk_report={"critical": False, "fragile_question": False, "flags": []},
        compiler_selection={"selected": False, "answer": None},
        allow_fragile_clean_multisupport=True,
    )
    assert run is True
    assert reason == "fragile_clean_multi_support:unique_count"
    assert _beam_required_operation_reason(reason) == "unique_count"
    assert _beam_candidate_has_required_operation("print(df['Club'].nunique())", "unique_count") is True
    assert _beam_candidate_has_required_operation("print(len(df['Club']))", "unique_count") is False

    assert _should_run_beam_candidates(
        question="What is the city name?",
        expected_answer_type="category",
        execution={"status": "passed"},
        verification={"status": "passed"},
        evidence_basis="primary_and_independent_verification_agree",
        evidence_tier="multi_support",
        final_answer="London",
        semantic_risk_report={"critical": False, "fragile_question": False, "flags": []},
        compiler_selection={"selected": False, "answer": None},
        allow_fragile_clean_multisupport=True,
    ) == (False, "clean_multi_support")


def test_beam_fragile_clean_multisupport_classifier_detects_task_shapes():
    assert _fragile_clean_multisupport_reason("How many unique neighbourhoods are there?", "number") == "unique_count"
    assert _fragile_clean_multisupport_reason("How many listings have missing host names?", "number") == "missingness"
    assert _fragile_clean_multisupport_reason("What is the average price?", "number") == "mean"
    assert _fragile_clean_multisupport_reason("What is the most common country?", "category") == "rank_common"
    assert _fragile_clean_multisupport_reason("Is there no player over 90?", "boolean") == "negated_boolean"


def test_beam_selector_requires_conservative_agreement():
    selection = _select_beam_answer(
        question="What is the total?",
        expected_answer_type="number",
        runtime_answer="5",
        runtime_basis="correlated_verification_agreement",
        runtime_tier="finite_support",
        selected_evidence_ids=["analysis_result:primary"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": False, "answer": None},
        beam_results=[
            {"candidate_id": "beam:1", "status": "passed", "answer": "6", "valid": True},
            {"candidate_id": "beam:2", "status": "passed", "answer": "6.0", "valid": True},
        ],
        semantic_risk_report={"critical": False, "fragile_question": True, "flags": ["correlated_verification"]},
        attempted=True,
        trigger_reason="risky_evidence_basis:correlated_verification_agreement",
    )
    assert selection["selected"] is True
    assert selection["overrode"] is True
    assert selection["selected_answer"] == "6"
    assert selection["selection_basis"] == "beam_candidates_agree"

    clean = _select_beam_answer(
        question="What is the total?",
        expected_answer_type="number",
        runtime_answer="5",
        runtime_basis="primary_and_independent_verification_agree",
        runtime_tier="multi_support",
        selected_evidence_ids=["analysis_result:primary", "verification:independent_query"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": False, "answer": None},
        beam_results=[
            {"candidate_id": "beam:1", "status": "passed", "answer": "6", "valid": True},
            {"candidate_id": "beam:2", "status": "passed", "answer": "6", "valid": True},
        ],
        semantic_risk_report={"critical": False, "fragile_question": False, "flags": []},
        attempted=True,
        trigger_reason="manual",
    )
    assert clean["selected"] is False
    assert clean["selected_answer"] == "5"


def test_beam_v2_selector_overrides_fragile_clean_multisupport_only_with_operation_agreement():
    selection = _select_beam_answer(
        question="How many unique clubs are represented?",
        expected_answer_type="number",
        runtime_answer="684",
        runtime_basis="primary_and_independent_verification_agree",
        runtime_tier="multi_support",
        selected_evidence_ids=["analysis_result:primary", "verification:independent_query"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": False, "answer": None},
        beam_results=[
            {
                "candidate_id": "beam:1",
                "status": "passed",
                "answer": "683",
                "valid": True,
                "required_operation_passed": True,
            },
            {
                "candidate_id": "beam:2",
                "status": "passed",
                "answer": "683",
                "valid": True,
                "required_operation_passed": True,
            },
            {
                "candidate_id": "beam:3",
                "status": "passed",
                "answer": "684",
                "valid": True,
                "required_operation_passed": False,
            },
        ],
        semantic_risk_report={"critical": False, "fragile_question": False, "flags": []},
        attempted=True,
        trigger_reason="fragile_clean_multi_support:unique_count",
        allow_clean_multisupport_override=True,
    )
    assert selection["selected"] is True
    assert selection["overrode"] is True
    assert selection["selected_answer"] == "683"
    assert selection["selection_basis"] == "beam_fragile_clean_multisupport_agree"
    assert selection["required_operation_reason"] == "unique_count"
    assert selection["required_operation_pass_count"] == 2

    blocked = _select_beam_answer(
        question="How many unique clubs are represented?",
        expected_answer_type="number",
        runtime_answer="684",
        runtime_basis="primary_and_independent_verification_agree",
        runtime_tier="multi_support",
        selected_evidence_ids=["analysis_result:primary", "verification:independent_query"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": False, "answer": None},
        beam_results=[
            {
                "candidate_id": "beam:1",
                "status": "passed",
                "answer": "683",
                "valid": True,
                "required_operation_passed": False,
            },
            {
                "candidate_id": "beam:2",
                "status": "passed",
                "answer": "683",
                "valid": True,
                "required_operation_passed": False,
            },
        ],
        semantic_risk_report={"critical": False, "fragile_question": False, "flags": []},
        attempted=True,
        trigger_reason="fragile_clean_multi_support:unique_count",
        allow_clean_multisupport_override=True,
    )
    assert blocked["selected"] is False
    assert blocked["selected_answer"] == "684"
    assert blocked["reason"] == "no_valid_beam_candidates"


def test_beam_v3_keeps_fragile_clean_multisupport_diagnostic_only():
    selection = _select_beam_answer(
        question="What is the average fare?",
        expected_answer_type="number",
        runtime_answer="201.05",
        runtime_basis="primary_and_independent_verification_agree",
        runtime_tier="multi_support",
        selected_evidence_ids=["analysis_result:primary", "verification:independent_query"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": False, "answer": None},
        beam_results=[
            {
                "candidate_id": "beam:1",
                "status": "passed",
                "answer": "201",
                "valid": True,
                "required_operation_passed": True,
            },
            {
                "candidate_id": "beam:2",
                "status": "passed",
                "answer": "201",
                "valid": True,
                "required_operation_passed": True,
            },
        ],
        semantic_risk_report={"critical": False, "fragile_question": False, "flags": []},
        attempted=True,
        trigger_reason="fragile_clean_multi_support:mean",
        allow_clean_multisupport_override=True,
        clean_multisupport_diagnostic_only=True,
    )
    assert selection["selected"] is False
    assert selection["overrode"] is False
    assert selection["selected_answer"] == "201.05"
    assert selection["reason"] == "fragile_clean_multisupport_diagnostic_only"


def test_portfolio_beam_v3_config_is_diagnostic_clean_multisupport():
    config = _portfolio_variant_config("data_research_runtime_portfolio_v2_beam_v3")
    assert config.variant_id == "portfolio_v2_beam_v3"
    assert config.beam_fragile_clean_multisupport is True
    assert config.beam_clean_multisupport_diagnostic_only is True


def test_portfolio_beam_v4_config_adds_compiler_veto_guard():
    config = _portfolio_variant_config("data_research_runtime_portfolio_v2_beam_v4")
    assert config.variant_id == "portfolio_v2_beam_v4"
    assert config.beam_fragile_clean_multisupport is True
    assert config.beam_clean_multisupport_diagnostic_only is True
    assert config.compiler_veto_simple_alternate is True
    assert config.enabled_features == [
        "beam_fragile_clean_multisupport",
        "beam_clean_multisupport_diagnostic_only",
        "compiler_veto_simple_alternate",
    ]


def test_portfolio_beam_v1_multisupport_audit_config_adds_only_audit_feature():
    config = _portfolio_variant_config("data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1")
    assert config.variant_id == "portfolio_v2_beam_v1_multisupport_audit_v1"
    assert config.multisupport_audit is True
    assert config.enabled_features == ["multisupport_audit"]


def test_portfolio_beam_v1_multisupport_audit_v1_1_config_adds_null_answer_feature():
    config = _portfolio_variant_config("data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1")
    assert config.variant_id == "portfolio_v2_beam_v1_multisupport_audit_v1_1"
    assert config.multisupport_audit is True
    assert config.multisupport_audit_null_answer is True
    assert config.enabled_features == ["multisupport_audit", "multisupport_audit_null_answer"]


def test_beam_v2_selector_keeps_negated_boolean_clean_multisupport_diagnostic_only():
    selection = _select_beam_answer(
        question="Are there no players over 90?",
        expected_answer_type="boolean",
        runtime_answer="False",
        runtime_basis="primary_and_independent_verification_agree",
        runtime_tier="multi_support",
        selected_evidence_ids=["analysis_result:primary", "verification:independent_query"],
        rejected_evidence_ids=[],
        compiler_selection={"selected": False, "answer": None},
        beam_results=[
            {
                "candidate_id": "beam:1",
                "status": "passed",
                "answer": "True",
                "valid": True,
                "required_operation_passed": True,
            },
            {
                "candidate_id": "beam:2",
                "status": "passed",
                "answer": "True",
                "valid": True,
                "required_operation_passed": True,
            },
        ],
        semantic_risk_report={"critical": False, "fragile_question": False, "flags": []},
        attempted=True,
        trigger_reason="fragile_clean_multi_support:negated_boolean",
        allow_clean_multisupport_override=True,
    )
    assert selection["selected"] is False
    assert selection["selected_answer"] == "False"
    assert selection["reason"] == "fragile_clean_multisupport_negated_boolean_diagnostic_only"


def test_beam_mode_selects_agreeing_candidates_after_failed_runtime(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("x\n1\n2\n3\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="beam_fix",
        question="What is the total x?",
        target="6",
        data_files=[csv_path],
        metadata={"type": "number"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    beam_payload = json.dumps(
        {
            "candidates": [
                {
                    "candidate_id": "beam_1",
                    "strategy": "sum",
                    "python_code": "import pandas as pd\ndf = pd.read_csv('data.csv')\nprint('Final answer:', int(df['x'].sum()))",
                },
                {
                    "candidate_id": "beam_2",
                    "strategy": "manual_sum",
                    "python_code": "import pandas as pd\ndf = pd.read_csv('data.csv')\nprint('Final answer:', sum(df['x'].tolist()))",
                },
                {
                    "candidate_id": "beam_3",
                    "strategy": "wrong",
                    "python_code": "print('Final answer:', 5)",
                },
            ]
        }
    )
    model = FakeModelAdapter(
        responses=[
            "```python\nraise RuntimeError('bad')\n```",
            "I cannot repair this.",
            "I cannot verify this.",
            beam_payload,
        ]
    )
    state = run_data_example("data_research_runtime_beam_repair_v1", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["beam_attempted"] is True
    assert prediction["beam_candidate_count"] == 3
    assert prediction["beam_valid_candidate_count"] == 3
    assert prediction["beam_selected"] is True
    assert prediction["beam_overrode"] is True
    assert prediction["evidence_selection_basis"] == "beam_candidates_agree"
    assert prediction["final_answer"] == "6"
    assert prediction["is_correct"] is True
    assert prediction["compiler_candidate_count"] > 0
    assert all("target_answer" not in call.lower() for call in model.calls)
    assert all("target answer:" not in call.lower() for call in model.calls)
    assert all("normalized_target" not in call.lower() for call in model.calls)


def test_beam_mode_prunes_schema_ungrounded_candidate_before_execution(tmp_path):
    csv_path = tmp_path / "players.csv"
    csv_path.write_text("Overall,Potential\n80,85\n90,88\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="beam_schema_guard",
        question="Are there players who have a greater overall score than their potential score?",
        target="True",
        data_files=[csv_path],
        metadata={"type": "boolean"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    beam_payload = json.dumps(
        {
            "candidates": [
                {
                    "candidate_id": "beam_1",
                    "strategy": "invented_column",
                    "python_code": "import pandas as pd\ndf = pd.read_csv('players.csv')\nprint('Final answer:', bool((df['overall_score'] > df['potential_score']).any()))",
                },
                {
                    "candidate_id": "beam_2",
                    "strategy": "exact_columns",
                    "python_code": "import pandas as pd\ndf = pd.read_csv('players.csv')\nprint('Final answer:', bool((df['Overall'] > df['Potential']).any()))",
                },
            ]
        }
    )
    model = FakeModelAdapter(
        responses=[
            "```python\nraise RuntimeError('bad')\n```",
            "I cannot repair this.",
            "I cannot verify this.",
            beam_payload,
        ]
    )

    state = run_data_example("data_research_runtime_beam_repair_v1", model, cfg, example)
    prediction = prediction_from_data_state(state)

    assert prediction["beam_attempted"] is True
    assert prediction["beam_candidate_count"] == 2
    assert prediction["beam_execution_success_count"] == 1
    assert prediction["beam_valid_candidate_count"] == 1
    pruned = [result for result in prediction["beam_results"] if result["candidate_id"] == "beam:beam_1"][0]
    assert pruned["status"] == "schema_grounding_error"
    assert pruned["schema_grounding_issues"] == ["overall_score", "potential_score"]
    assert "overall_score" in pruned["stderr"]


def test_portfolio_beam_mode_keeps_portfolio_fix_without_beam_needed(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("city,country\nNew York,United States\nParis,France\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="portfolio_beam_type_fix",
        question="Is the city with the most billionaires in the United States?",
        target="True",
        data_files=[csv_path],
        metadata={"type": "boolean"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter(
        responses=[
            "```python\nprint('Final answer:', 'New York')\n```",
            "I cannot repair this.",
            "```python\nprint('Final answer:', 'New York')\n```",
        ]
    )
    state = run_data_example("data_research_runtime_portfolio_v2_beam_v1", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["portfolio_overrode"] is True
    assert prediction["portfolio_selected_source"] == "compiler"
    assert prediction["final_answer"] == "True"
    assert prediction["beam_attempted"] is False
    assert prediction["evidence_selection_basis"] == "portfolio_compiler_type_repair"


def test_multisupport_audit_mode_repairs_high_risk_false_agreement(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("name,age\nA,10\nB,\nC,30\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="multisupport_audit_missingness",
        question="How many rows have missing age?",
        target="1",
        data_files=[csv_path],
        metadata={"type": "number"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    wrong_code = (
        "```python\n"
        "import pandas as pd\n"
        "df = pd.read_csv('data.csv')\n"
        "print('Final answer:', int((df['age'] == 'missing').sum()))\n"
        "```"
    )
    repair_code = (
        "```python\n"
        "import pandas as pd\n"
        "df = pd.read_csv('data.csv')\n"
        "print('Final answer:', int(df['age'].isna().sum()))\n"
        "```"
    )
    model = FakeModelAdapter(responses=[wrong_code, wrong_code, repair_code])

    state = run_data_example(
        "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1",
        model,
        cfg,
        example,
    )
    prediction = prediction_from_data_state(state)

    assert prediction["portfolio_variant_id"] == "portfolio_v2_beam_v1_multisupport_audit_v1"
    assert prediction["portfolio_variant_features"] == ["multisupport_audit"]
    assert prediction["multisupport_audit_applicable"] is True
    assert prediction["multisupport_audit_risk_level"] == "critical"
    assert "suspicious_missingness_count" in prediction["multisupport_audit_flags"]
    assert prediction["multisupport_demoted"] is True
    assert prediction["multisupport_repair_triggered"] is True
    assert prediction["multisupport_repair_selected"] is True
    assert prediction["multisupport_selected_source"] == "simple_alternate"
    assert prediction["evidence_selection_basis"] == "multisupport_audit_simple_repair"
    assert prediction["final_answer"] == "1"
    assert prediction["is_correct"] is True
    assert all("target_answer" not in call.lower() for call in model.calls)
    assert all("normalized_target" not in call.lower() for call in model.calls)


def test_multisupport_audit_v1_1_repairs_null_rank_false_agreement(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("gender,survived\nfemale,1\nfemale,1\nmale,0\nmale,1\n", encoding="utf-8")
    example = DataAnalysisExample(
        id="multisupport_audit_null_rank",
        question="What's the most common gender among the survivors?",
        target="female",
        data_files=[csv_path],
        metadata={"type": "category"},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    wrong_code = (
        "```python\n"
        "import pandas as pd\n"
        "df = pd.read_csv('data.csv')\n"
        "survivors = df[df['survived'] == 'yes']\n"
        "answer = survivors['gender'].value_counts().idxmax() if not survivors.empty else None\n"
        "print('Final answer:', answer)\n"
        "```"
    )
    repair_code = (
        "```python\n"
        "import pandas as pd\n"
        "df = pd.read_csv('data.csv')\n"
        "survivors = df[df['survived'] == 1]\n"
        "print('Final answer:', survivors['gender'].value_counts().idxmax())\n"
        "```"
    )
    model = FakeModelAdapter(responses=[wrong_code, wrong_code, repair_code])

    state = run_data_example(
        "data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1",
        model,
        cfg,
        example,
    )
    prediction = prediction_from_data_state(state)

    assert prediction["portfolio_variant_id"] == "portfolio_v2_beam_v1_multisupport_audit_v1_1"
    assert prediction["portfolio_variant_features"] == ["multisupport_audit", "multisupport_audit_null_answer"]
    assert prediction["multisupport_audit_applicable"] is True
    assert prediction["multisupport_audit_risk_level"] == "critical"
    assert "null_answer_multisupport_risk" in prediction["multisupport_audit_flags"]
    assert prediction["multisupport_demoted"] is False
    assert prediction["multisupport_repair_triggered"] is True
    assert prediction["multisupport_repair_selected"] is True
    assert prediction["multisupport_selected_source"] == "simple_alternate"
    assert prediction["evidence_selection_basis"] == "multisupport_audit_simple_repair"
    assert prediction["final_answer"] == "female"
    assert prediction["is_correct"] is True
    assert all("target_answer" not in call.lower() for call in model.calls)
    assert all("normalized_target" not in call.lower() for call in model.calls)
