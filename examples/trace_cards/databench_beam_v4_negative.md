# Trace Card: Beam v4 Negative Result

## Task

DataBench dev500 comparison.

## Baseline Behavior

`data_research_runtime_portfolio_v2_beam_v1` scored 81.2%.

## Variant Behavior

`data_research_runtime_portfolio_v2_beam_v4` added a compiler-veto guard that
looked positive in offline replay.

## Target

Aggregate benchmark comparison.

## Trace Summary

Fresh dev500 validation found one v4 fix and one v4 regression.

## Root Cause

Replay-positive selector logic did not produce a net gain on fresh live
evaluation.

## Fix Or Attempted Fix

Do not promote v4. Keep beam v1 as the frozen comparison baseline.

## Result

Both modes scored 81.2%, but v4 was slower by 5.35s/problem.

## Interview Lesson

Offline replay is useful for triage, but promotion needs fresh validation and
latency accounting.
