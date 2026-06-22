---
playbook_id: negated_boolean
title: Negated Boolean Statement
task_types:
  - negated_boolean
  - boolean_existential
triggers:
  - no
  - there are no
  - there were no
  - without
  - not
anti_triggers:
  - count
obligations:
  - Translate the statement into a counterexample count.
  - Answer True only when the counterexample count is zero.
  - Do not answer the unnegated condition by accident.
verification_checks:
  - Print or compute the counterexample count before the final boolean.
  - Verify strict versus inclusive threshold wording.
repair_hints:
  - If the code computes "exists counterexample", invert it when answering the original no/none statement.
source_note: internal_curated_from_databench_failures
---

# Negated Boolean Statement

Use this when a natural-language statement contains no/none/not/without.
