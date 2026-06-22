---
playbook_id: boolean_existential
title: Boolean Existential Check
task_types:
  - boolean_existential
triggers:
  - are there any
  - is there any
  - does any
  - do any
  - has any
  - have any
anti_triggers:
  - list all
obligations:
  - Compute the boolean condition directly from filtered rows.
  - Print exactly True or False, not an intermediate row, label, or count.
  - Keep each requested condition as an explicit filter before calling any/all/len.
verification_checks:
  - Recompute the condition with an alternate mask or row-count expression.
  - Confirm that the final answer is scalar boolean text.
repair_hints:
  - If the output is an entity or number, convert it to the truth value of the condition.
source_note: internal_curated_from_databench_failures
---

# Boolean Existential Check

Use this when the question asks whether any rows satisfy a condition.
