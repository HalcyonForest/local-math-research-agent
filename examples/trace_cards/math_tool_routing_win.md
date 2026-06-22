# Trace Card: MATH Tool Routing Win

## Task

MATH500-style symbolic/numeric reasoning task.

## Baseline Behavior

`strong_prompt` relies on the model's internal arithmetic and symbolic
manipulation. On Qwen3.5-4B this mode scored 15.8%.

## Variant Behavior

`adaptive_tools_or_minimal_strategy` routes toolable tasks to deterministic
Python/SymPy execution and uses compact strategy context for non-toolable tasks.
This mode scored 27.6%.

## Trace Summary

The runtime classifies the problem, routes to tool execution when deterministic
computation is useful, stores candidates, verifies format/numeric/symbolic
equivalence, and selects evidence-backed answers.

## Root Cause

Small local models often fail arithmetic and algebraic manipulation even when
the high-level plan is reasonable.

## Fix

Move computation into external tools and let the model focus on decomposition
and final answer formatting.

## Result

Prompt-only 15.8% moved to 27.6% with adaptive tool/strategy routing.

## Interview Lesson

The value is not "Python exists"; the value is a measured runtime that decides
when tools help, records evidence, and verifies candidates under controlled
ablations.
