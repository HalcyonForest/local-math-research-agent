from __future__ import annotations

from pathlib import Path

import pandas as pd

from langgraph_math_research_agent.config import HarnessConfig
from langgraph_math_research_agent.data_analysis.artifacts import build_dataset_artifacts
from langgraph_math_research_agent.data_analysis.datasets import DataAnalysisExample, load_data_analysis_dataset
from langgraph_math_research_agent.data_analysis.query_compiler import (
    QueryExecutionResult,
    compile_query_candidates,
    execute_query_candidate,
    select_compiler_evidence,
)
from langgraph_math_research_agent.data_analysis.runtime import prediction_from_data_state, run_data_example
from langgraph_math_research_agent.models.fake import FakeModelAdapter


FIXTURE = Path("tests/fixtures/data_analysis/tasks.jsonl")


def _run_compiler(question: str, csv_path: Path, expected_type: str = "number"):
    artifacts = build_dataset_artifacts([csv_path])
    candidates = compile_query_candidates(question, [csv_path], artifacts, max_candidates=5)
    results = [execute_query_candidate(candidate, cwd=csv_path.parent) for candidate in candidates]
    selection = select_compiler_evidence(results, expected_type)
    return candidates, results, selection


def test_compiler_sum_mean_and_argmax_fixture():
    examples = load_data_analysis_dataset(FIXTURE)
    revenue = examples[0]
    candidates, results, selection = _run_compiler(revenue.question, revenue.data_files[0], "number")
    assert candidates
    assert "sum" in {candidate.intent for candidate in candidates}
    assert selection.selected is True
    assert selection.answer == "840"

    segment = examples[1]
    candidates, results, selection = _run_compiler(segment.question, segment.data_files[0], "category")
    assert "argmax" in {candidate.intent for candidate in candidates}
    assert selection.selected is True
    assert selection.answer == "enterprise"


def test_compiler_count_filter_exists_and_common_modes(tmp_path):
    csv_path = tmp_path / "survey.csv"
    csv_path.write_text(
        "person,borough,score,wear_glasses,hour\n"
        "a,BROOKLYN,4,Constantly,0\n"
        "b,QUEENS,2,Never,12\n"
        "c,QUEENS,5,Constantly,0\n",
        encoding="utf-8",
    )
    _, _, selection = _run_compiler("How many people have score above 3?", csv_path, "number")
    assert selection.selected is True
    assert selection.answer == "2"

    _, _, selection = _run_compiler("Are there any people in Brooklyn?", csv_path, "boolean")
    assert selection.selected is True
    assert selection.answer == "True"

    _, _, selection = _run_compiler("What is the most common borough?", csv_path, "category")
    assert selection.selected is True
    assert selection.answer == "QUEENS"

    _, _, selection = _run_compiler("How many records were raised at midnight?", csv_path, "number")
    assert selection.selected is True
    assert selection.answer == "2"


def test_compiler_min_max_and_zero_filter(tmp_path):
    csv_path = tmp_path / "people.csv"
    csv_path.write_text(
        "name,age,siblings_spouses,body_complexity\n"
        "a,19,0,Very thin\n"
        "b,44,2,Average\n"
        "c,31,0,Average\n",
        encoding="utf-8",
    )
    _, _, selection = _run_compiler("What is the age of the youngest person?", csv_path, "number")
    assert selection.selected is True
    assert selection.answer == "19"

    _, _, selection = _run_compiler("How many people boarded without any siblings or spouses?", csv_path, "number")
    assert selection.selected is True
    assert selection.answer == "2"

    _, _, selection = _run_compiler("Which body complexity has the least number of respondents?", csv_path, "category")
    assert selection.selected is True
    assert selection.answer == "Very thin"


def test_compiler_boolean_comparison_intents(tmp_path):
    csv_path = tmp_path / "survey.csv"
    csv_path.write_text(
        "person,borough,score,active\n"
        "a,Brooklyn,4,True\n"
        "b,Queens,2,True\n"
        "c,Queens,5,True\n",
        encoding="utf-8",
    )

    candidates, _, selection = _run_compiler("Are all people active?", csv_path, "boolean")
    assert "all_condition" in {candidate.intent for candidate in candidates}
    assert selection.selected is True
    assert selection.answer == "True"

    candidates, _, selection = _run_compiler("Are there any people in Brooklyn?", csv_path, "boolean")
    assert "any_condition" in {candidate.intent for candidate in candidates} or "exists" in {candidate.intent for candidate in candidates}
    assert selection.selected is True
    assert selection.answer == "True"

    candidates, _, selection = _run_compiler("Is the average score above 3?", csv_path, "boolean")
    assert "aggregate_threshold_check" in {candidate.intent for candidate in candidates}
    assert selection.selected is True
    assert selection.answer == "True"


def test_compiler_abstains_on_ambiguous_question(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("a,b\n1,2\n3,4\n", encoding="utf-8")
    candidates, results, selection = _run_compiler("What should we conclude from this dataset?", csv_path, "category")
    assert candidates == []
    assert selection.selected is False
    assert selection.basis == "no_valid_candidate"


def test_compiler_runtime_has_zero_llm_calls_and_no_target_prompt_leakage():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    assert example.target == "840"
    state = run_data_example("data_query_compiler_only", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["llm_calls"] == 0
    assert prediction["compiler_candidate_count"] > 0
    assert prediction["compiler_selected"] is True
    assert prediction["final_answer"] == "840"
    assert model.calls == []


def test_runtime_compiler_does_not_inject_compiler_artifacts_into_solver_prompt():
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    model = FakeModelAdapter()
    example = load_data_analysis_dataset(FIXTURE, max_examples=1)[0]
    state = run_data_example("data_research_runtime_compiler", model, cfg, example)
    prediction = prediction_from_data_state(state)
    assert prediction["compiler_candidate_count"] > 0
    assert prediction["compiler_artifact_count"] >= 3
    assert model.calls
    assert all("CompilerCandidateArtifact" not in call for call in model.calls)
    assert all("CompilerSelectionArtifact" not in call for call in model.calls)


def test_compiler_ignores_hidden_metadata(tmp_path):
    csv_path = tmp_path / "data.csv"
    pd.DataFrame({"x": [1, 2, 3]}).to_csv(csv_path, index=False)
    example = DataAnalysisExample(
        id="hidden_meta",
        question="What is the total x?",
        target="6",
        data_files=[csv_path],
        metadata={"gold": "999", "answer": "999", "columns_used": ["not_a_column"]},
    )
    cfg = HarnessConfig(model_backend="fake", dataset_path=str(FIXTURE), max_runtime_sec_per_problem=10)
    state = run_data_example("data_query_compiler_only", FakeModelAdapter(), cfg, example)
    assert state["final_answer"] == "6"


def test_compiler_conflict_margin_abstains_on_close_answer_groups():
    selection = select_compiler_evidence(
        [
            QueryExecutionResult("a", "sum", "passed", "10", confidence=0.72),
            QueryExecutionResult("b", "mean", "passed", "11", confidence=0.70),
        ],
        "number",
        conflict_margin=True,
        margin=0.08,
    )
    assert selection.selected is False
    assert selection.basis == "conflict_margin_abstain"


def test_compiler_boolean_forced_rejects_yes_no_aliases():
    relaxed = select_compiler_evidence(
        [QueryExecutionResult("a", "exists", "passed", "Yes", confidence=0.9)],
        "boolean",
    )
    assert relaxed.selected is True

    forced = select_compiler_evidence(
        [QueryExecutionResult("a", "exists", "passed", "Yes", confidence=0.9)],
        "boolean",
        boolean_forced=True,
    )
    assert forced.selected is False
    assert forced.basis == "no_valid_candidate"
