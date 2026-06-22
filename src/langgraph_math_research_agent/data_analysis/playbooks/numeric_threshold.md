---
playbook_id: numeric_threshold
title: Numeric Threshold Filter
task_types:
  - numeric_threshold
triggers:
  - above
  - below
  - greater than
  - less than
  - more than
  - at least
  - under
  - taller than
anti_triggers: []
obligations:
  - Identify the numeric column named by the question, not the first numeric column.
  - Use the strict or inclusive comparison implied by the wording.
  - Convert strings to numeric with coercion only after checking the intended column.
verification_checks:
  - Independently recompute the filtered row count or threshold aggregate.
  - Check min/max of the target numeric column as a sanity bound.
repair_hints:
  - If the comparison column is missing, inspect exact schema names before guessing.
source_note: internal_curated_from_databench_failures
---

# Numeric Threshold Filter

Use this for above/below/greater-than/less-than filters.
