from __future__ import annotations

from langgraph_math_research_agent.data_analysis.step_planner import build_step_plan, build_step_plan_context


def test_step_plan_contains_fixed_six_steps_and_required_operations():
    probe = {
        "likely_operations": ["unique_count"],
        "required_operations": ["nunique", "drop_duplicates"],
    }

    plan = build_step_plan("How many unique cities are there?", [], probe).to_dict()

    assert [step["step_id"] for step in plan["steps"]] == [
        "ground_columns",
        "ground_values",
        "filter_rows",
        "aggregate_or_rank",
        "scalarize_answer",
        "independent_check",
    ]
    assert plan["required_operations"] == ["nunique", "drop_duplicates"]
    assert plan["steps"][3]["required_operation"] == ["nunique", "drop_duplicates"]


def test_step_plan_context_is_bounded_and_target_free():
    probe = {"likely_operations": ["mean"], "required_operations": ["mean"]}
    plan = build_step_plan("What is the average spend?", [], probe)

    context = build_step_plan_context(plan, max_chars=240)

    assert len(context) <= 240
    assert "STEP PLAN" in context
    assert "target" not in context.lower() or "target-free" in context.lower()

