# Trace Card: False Multi-Support Fix

## Task

`databench_020_002_Titanic`

Question: "What's the most common gender among the survivors?"

## Baseline Behavior

`data_research_runtime_portfolio_v2_beam_v1` answered `None`.

Evidence basis: `primary_and_independent_verification_agree`.

Evidence tier: `multi_support`.

## Variant Behavior

`data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` flagged a
null-like strong-support answer and triggered one simple alternate repair.

## Target

`female`

## Trace Summary

The baseline looked strongly supported because primary and verification agreed.
The audit treated null-like strong agreement on a category/rank question as
suspicious, demoted the support, and allowed repair.

## Root Cause

Verification agreed with the same wrong grounding/query rather than providing
independent evidence.

## Fix

Add a target-free null-answer risk flag for strong support on non-boolean
lookup/rank/aggregate questions.

## Result

Fixed on dev30, dev100, and dev250 with zero observed regressions.

## Interview Lesson

Agreement is not enough. Agent verification has to check answer provenance and
grounding, not only answer strings.
