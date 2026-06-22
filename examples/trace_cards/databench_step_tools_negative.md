# Trace Card: Step Tools Negative Result

## Task

DataBench dev250 comparison.

## Baseline Behavior

`data_research_runtime_portfolio_v2_beam_v2` scored 82.0%.

## Variant Behavior

`data_research_runtime_portfolio_v2_beam_v2_step_tools_v1` injected grounding
probe context, a step plan, and a `STEP_OUTPUTS_JSON` contract into primary and
verification prompts.

## Target

Aggregate benchmark comparison.

## Trace Summary

The step-tools variant increased observable intermediate data, but the model
often failed the contract or became distracted by it.

## Root Cause

The procedural prompt burden was too high for the local model and increased
repair churn.

## Fix Or Attempted Fix

Rejected as an accuracy mode. Step validation remains useful as a possible
post-hoc diagnostic direction.

## Result

Accuracy dropped from 82.0% to 72.0%; latency rose from 51.7s/problem to
79.2s/problem.

## Interview Lesson

More structure is not automatically better. Controlled ablations prevented a
plausible but harmful scaffold from being promoted.
