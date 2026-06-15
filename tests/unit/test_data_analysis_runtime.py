from __future__ import annotations

from pathlib import Path

from langgraph_math_research_agent.data_analysis.artifacts import build_artifact_context, build_dataset_artifacts
from langgraph_math_research_agent.data_analysis.code_runner import extract_python_code, run_python_code
from langgraph_math_research_agent.data_analysis.datasets import load_data_analysis_dataset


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

