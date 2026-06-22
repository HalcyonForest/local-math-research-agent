---
playbook_id: time_date_grounding
title: Time and Date Grounding
task_types:
  - time_date_grounding
triggers:
  - date
  - day
  - month
  - year
  - hour
  - midnight
  - noon
  - time
anti_triggers: []
obligations:
  - Inspect whether time is encoded as datetime text, numeric hour, or category.
  - Parse dates only when the raw values look like dates or timestamps.
  - Map midnight/noon according to the column encoding, not outside assumptions.
verification_checks:
  - Recompute using parsed datetime accessors or explicit encoded values.
  - Check min/max or examples of the date/time column.
repair_hints:
  - If no rows match, inspect raw date/time examples before changing the threshold.
source_note: internal_curated_from_databench_failures
---

# Time and Date Grounding

Use this when date/time phrases must be mapped to encoded values.
