---
playbook_id: mean_denominator
title: Mean Denominator Check
task_types:
  - mean_denominator
triggers:
  - average
  - mean
  - rate
  - percentage
  - percent
  - ratio
anti_triggers: []
obligations:
  - Name the numerator and denominator in code variables.
  - Check missing values before computing the mean/rate.
  - Do not fill missing numeric values with zero unless the question explicitly says so.
verification_checks:
  - Recompute numerator, denominator, and final ratio separately.
  - Preserve numeric precision in the final answer.
repair_hints:
  - If the answer is rounded, print the unrounded scalar.
source_note: internal_curated_best_practice
---

# Mean Denominator Check

Use this for averages, rates, percentages, and ratios.
