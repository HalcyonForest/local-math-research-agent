---
playbook_id: groupby_rank_argmax
title: Groupby Rank / Argmax
task_types:
  - groupby_rank
triggers:
  - most
  - least
  - highest
  - lowest
  - largest
  - smallest
  - top
  - bottom
anti_triggers:
  - average of all
obligations:
  - Separate grouping column from value/count column.
  - Use groupby/value_counts and sort by the aggregate, not by label.
  - Return the winning scalar category or requested property only.
verification_checks:
  - Recompute using value_counts or an explicit groupby sort.
  - Inspect ties and choose deterministically only when no tie rule is specified.
repair_hints:
  - If the output is a Series/list, extract one scalar winner.
source_note: internal_curated_from_databench_failures
---

# Groupby Rank / Argmax

Use this for most/least/highest/lowest/top questions.
