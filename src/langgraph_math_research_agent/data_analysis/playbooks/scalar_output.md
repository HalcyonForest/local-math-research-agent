---
playbook_id: scalar_output
title: Scalar Final Output
task_types:
  - scalar_output
triggers:
  - what is
  - what's
  - which
  - who
  - where
  - final answer
anti_triggers:
  - list all
  - find all
obligations:
  - Print exactly one scalar final answer.
  - Convert Series, Index, list, dict, or array outputs to the requested scalar.
  - For boolean tasks, print True or False only.
verification_checks:
  - Confirm the final printed value is scalar-like.
  - Confirm the final answer type matches the question.
repair_hints:
  - If pandas returns a list-like object, select the requested element before printing.
source_note: internal_curated_from_databench_failures
---

# Scalar Final Output

Use this to prevent format and answer-type failures.
