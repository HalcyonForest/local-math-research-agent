from __future__ import annotations


DATA_RESEARCH_SKILLS = [
    {
        "skill_id": "inspect_schema_first",
        "name": "Inspect schema first",
        "procedure": "List tables, columns, row counts, and likely join/group keys before computing.",
    },
    {
        "skill_id": "compare_against_baseline",
        "name": "Compare against baseline",
        "procedure": "Compute the obvious aggregate first, then compare any claimed pattern against it.",
    },
    {
        "skill_id": "check_missing_values",
        "name": "Check missing values",
        "procedure": "Check null/blank values before ranking, averaging, or counting.",
    },
    {
        "skill_id": "groupby_and_rank",
        "name": "Groupby and rank",
        "procedure": "For best/worst/top questions, group by the entity and sort the aggregate.",
    },
    {
        "skill_id": "holdout_or_sanity_check",
        "name": "Holdout or sanity check",
        "procedure": "Validate the result with an independent query or a small hand-check.",
    },
    {
        "skill_id": "search_for_outliers",
        "name": "Search for outliers",
        "procedure": "Inspect min/max and unusual rows before making a global claim.",
    },
    {
        "skill_id": "avoid_leakage",
        "name": "Avoid leakage",
        "procedure": "Do not use target-like columns or future information as explanatory features.",
    },
    {
        "skill_id": "verify_with_independent_query",
        "name": "Verify with independent query",
        "procedure": "Recompute the final answer a second way before returning it.",
    },
    {
        "skill_id": "validate_units_and_denominators",
        "name": "Validate units and denominators",
        "procedure": "For rates, percentages, and averages, name the denominator and verify the output scale.",
    },
]


def data_skill_context() -> str:
    lines = ["RESEARCH SKILLS"]
    for skill in DATA_RESEARCH_SKILLS:
        lines.append(f"- {skill['skill_id']}: {skill['procedure']}")
    return "\n".join(lines)
