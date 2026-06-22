# Trace Card: DataBench Beam Schema Alias Win

## Task

FIFA DataBench tasks with CSV headers such as `Overall<gx:number>`.

## Baseline Behavior

Beam candidates often generated pandas code using human-readable aliases like
`Overall`, which did not exist in the raw CSV.

## Variant Behavior

Schema alias canonicalization rewrote beam candidate code to exact CSV headers
before execution.

## Target

Varies by task. The validated tail30 run fixed multiple FIFA tasks after
canonicalization.

## Trace Summary

Offline replay showed alias rewrites could make previously failed beam
candidates executable. Live tail30 validation reproduced the mechanism:
`portfolio_v2` scored 15/30 and `portfolio_v2_beam_v1` scored 22/30 in the
canonicalization run.

## Root Cause

The model understood the semantic column name but not the exact benchmark header
syntax.

## Fix

Target-free schema alias canonicalization before candidate execution.

## Result

Strong small-slice validation for schema grounding as an engineering fix.

## Interview Lesson

Better grounding can beat wider search. The harness found this through replay
before spending on live eval.
