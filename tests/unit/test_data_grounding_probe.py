from __future__ import annotations

import pandas as pd

from langgraph_math_research_agent.data_analysis.grounding_probe import (
    build_grounding_probe,
    build_grounding_probe_context,
)


def test_grounding_probe_matches_columns_values_and_operations(tmp_path):
    csv_path = tmp_path / "people.csv"
    pd.DataFrame(
        {
            "Overall<gx:number>": [1, 2, 3],
            "City": ["BROOKLYN", "Queens", "Bronx"],
            "Spend": [10.0, 20.0, 30.0],
        }
    ).to_csv(csv_path, index=False)

    report = build_grounding_probe(
        "What is the average Spend for city Brooklyn in people.csv?",
        [csv_path],
        [],
    ).to_dict()

    assert any(item["column"] == "Spend" for item in report["resolved_columns"])
    assert any(item["column"] == "City" and item["value"] == "BROOKLYN" for item in report["resolved_values"])
    assert any(item["matched_row_count"] == 1 for item in report["candidate_filters"])
    assert "mean" in report["likely_operations"]
    assert "mean" in report["required_operations"]
    assert build_grounding_probe_context(report, max_chars=300)


def test_grounding_probe_alias_and_zero_row_warning(tmp_path):
    csv_path = tmp_path / "scores.csv"
    pd.DataFrame({"Overall<gx:number>": [1, 2], "Team": ["A", "B"]}).to_csv(csv_path, index=False)

    report = build_grounding_probe("How many unique Overall values are there for team C?", [csv_path], []).to_dict()

    assert any(item["column"] == "Overall<gx:number>" and item["method"] == "alias_column" for item in report["resolved_columns"])
    assert "unique_count" in report["likely_operations"]

