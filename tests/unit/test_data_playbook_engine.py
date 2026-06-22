from __future__ import annotations

from langgraph_math_research_agent.data_analysis.artifacts import build_dataset_artifacts
from langgraph_math_research_agent.data_analysis.datasets import load_data_analysis_dataset
from langgraph_math_research_agent.data_analysis.playbook_engine import (
    build_playbook_context,
    classify_data_task,
    evaluate_playbook_obligations,
    load_playbooks,
    select_playbooks,
)


FIXTURE = "tests/fixtures/data_analysis/tasks.jsonl"


def _artifacts():
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    return build_dataset_artifacts(example.data_files)


def test_markdown_playbooks_parse_into_structured_specs():
    playbooks = load_playbooks()
    playbook_ids = {playbook.playbook_id for playbook in playbooks}
    assert {
        "boolean_existential",
        "negated_boolean",
        "numeric_threshold",
        "groupby_rank_argmax",
        "mean_denominator",
        "categorical_filter_grounding",
        "time_date_grounding",
        "scalar_output",
    }.issubset(playbook_ids)
    assert all(playbook.obligations for playbook in playbooks)
    assert all(playbook.verification_checks for playbook in playbooks)


def test_task_classifier_detects_core_data_task_types():
    artifacts = _artifacts()
    assert "boolean_existential" in classify_data_task("Are there any orders above 100?", artifacts).task_types
    assert "negated_boolean" in classify_data_task("Are there no customers without spend?", artifacts).task_types
    assert "numeric_threshold" in classify_data_task("How many orders are greater than 100?", artifacts).task_types
    assert "mean_denominator" in classify_data_task("What is the average spend?", artifacts).task_types
    assert "groupby_rank" in classify_data_task("Which region has the most customers?", artifacts).task_types
    assert "categorical_filter" in classify_data_task("How many customers are in region 'EU'?", artifacts).task_types
    assert "time_date_grounding" in classify_data_task("How many rows were created at midnight?", artifacts).task_types


def test_relevant_selection_differs_from_random_and_wrong_domain_controls():
    artifacts = _artifacts()
    question = "What is the average spend by segment?"
    relevant = select_playbooks(question, artifacts, control="relevant", max_playbooks=2)
    random_a = select_playbooks(question, artifacts, control="random", max_playbooks=2)
    random_b = select_playbooks(question, artifacts, control="random", max_playbooks=2)
    wrong = select_playbooks(question, artifacts, control="wrong_domain", max_playbooks=2)
    assert "mean_denominator" in relevant.selected_playbook_ids
    assert random_a.selected_playbook_ids == random_b.selected_playbook_ids
    assert wrong.control == "wrong_domain"
    assert all(playbook.domain != "data_analysis" for playbook in wrong.playbooks)


def test_playbook_context_is_bounded_and_obligation_focused():
    selection = select_playbooks("What is the average spend by segment?", _artifacts(), control="relevant", max_playbooks=2)
    context = build_playbook_context(selection, max_chars=450)
    assert "DATA ANALYSIS PLAYBOOKS" in context
    assert "Obligations:" in context
    assert len(context) <= 450


def test_obligation_evaluator_catches_common_failures():
    boolean_selection = select_playbooks("Are there any people in Brooklyn?", [], control="relevant", max_playbooks=2)
    boolean_report = evaluate_playbook_obligations(
        boolean_selection,
        "print('Final answer:', 'Brooklyn')",
        None,
        {"status": "passed", "answer": "Brooklyn"},
    )
    assert "boolean_scalar_output" in boolean_report.failed_obligations

    mean_selection = select_playbooks("What is the average score?", [], control="relevant", max_playbooks=2)
    mean_report = evaluate_playbook_obligations(
        mean_selection,
        "print('Final answer:', df['score'].mean())",
        None,
        {"status": "passed", "answer": "3.5"},
    )
    assert "mean_denominator_check" in mean_report.failed_obligations

    category_selection = select_playbooks("How many people are in borough Brooklyn?", [], control="relevant", max_playbooks=2)
    category_report = evaluate_playbook_obligations(
        category_selection,
        "filtered = df[df['borough'] == 'Brooklyn']\nprint('Final answer:', len(filtered))",
        None,
        {"status": "passed", "answer": "2"},
    )
    assert "categorical_value_grounding" in category_report.failed_obligations

    copied_report = evaluate_playbook_obligations(
        category_selection,
        "print('Final answer:', df['borough'].value_counts().idxmax())",
        "print('Final answer:', df['borough'].value_counts().idxmax())",
        {"status": "passed", "answer": "BROOKLYN"},
    )
    assert "independent_verification_differs" in copied_report.failed_obligations


def test_playbook_engine_ignores_target_like_artifact_fields():
    artifacts = [{"artifact_type": "DatasetSchemaArtifact", "columns": ["x"], "target": "SECRET_TARGET"}]
    selection = select_playbooks("What is the average x?", artifacts, control="relevant", max_playbooks=2)
    context = build_playbook_context(selection)
    assert "SECRET_TARGET" not in context
    assert "target" not in selection.to_dict()["task_type_report"]["signals"]
