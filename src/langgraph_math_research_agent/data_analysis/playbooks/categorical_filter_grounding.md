---
playbook_id: categorical_filter_grounding
title: Categorical Filter Grounding
task_types:
  - categorical_filter
triggers:
  - city
  - country
  - nationality
  - borough
  - category
  - segment
  - region
  - type
  - starts with
anti_triggers: []
obligations:
  - Inspect observed values before filtering categorical text.
  - Use case-insensitive exact matching when the value is present with different case.
  - Avoid substring filters unless the question explicitly asks for starts-with/contains.
verification_checks:
  - Recompute with normalized string values or value_counts.
  - Confirm that every categorical filter came from the question.
repair_hints:
  - If the filter returns no rows, inspect unique values and casing.
source_note: internal_curated_from_databench_failures
---

# Categorical Filter Grounding

Use this when a task depends on matching categorical values.
