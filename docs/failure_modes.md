# Failure Modes

This document records concrete failure patterns from the harness. It is meant
for trace review and interview discussion, not as a benchmark claim.

## FM01: False Multi-Support

Case: `databench_020_002_Titanic`

- Question: "What's the most common gender among the survivors?"
- Baseline answer: `None`
- Variant answer: `female`
- Target: `female`
- Observed trace: primary and verification agreed, so the answer received
  `multi_support`.
- Root cause: agreement was about the same wrong grounding, not independent
  evidence.
- Fix attempted: `multisupport_audit_v1_1` flagged null-like strong support and
  allowed one simple alternate repair.
- Result: fixed on dev30/dev100/dev250 with zero observed regressions.
- Lesson: answer agreement is not enough; verification must inspect grounding.

## FM02: Schema Alias Mismatch

Case: FIFA DataBench tasks around exact CSV headers such as
`Overall<gx:number>`.

- Baseline behavior: generated pandas code often used human-friendly aliases
  like `Overall`.
- Root cause: model saw semantic column names but not exact CSV headers.
- Fix attempted: schema alias canonicalization for beam candidates.
- Result: tail30 live validation improved from 15/30 to 22/30 in the specific
  beam canonicalization run.
- Lesson: schema grounding is often more valuable than more candidate width.

## FM03: Step-Tools Contract Overload

Case: `data_research_runtime_portfolio_v2_beam_v2_step_tools_v1`

- Hypothesis: force the model to produce `STEP_OUTPUTS_JSON` and follow a
  deterministic step plan.
- Result: dev250 dropped from 82.0% to 72.0%; latency rose from 51.7s/problem
  to 79.2s/problem.
- Root cause: the prompt contract burdened a small local model and increased
  repair churn.
- Lesson: validators should often be post-hoc diagnostics, not extra primary
  prompt obligations.

## FM04: Beam v4 Search Without Net Gain

Case: `beam_v4` on dev500. This is the beam v4 negative result.

- Hypothesis: more guarded beam selection should improve over `beam_v1`.
- Result: both modes scored 81.2%, but `beam_v4` was slower by 5.35s/problem.
- Root cause: one new fix was offset by one new regression.
- Lesson: replay-positive selector guards still need fresh validation.

## FM05: Compiler As Blind Fallback

- Hypothesis: deterministic query compiler can replace weak model answers.
- Observation: compiler candidates are useful for diagnostics and agreement
  checks, but low-confidence deterministic candidates can be wrong.
- Decision: compiler can confirm, flag disagreement, and support repair, but it
  should not blindly replace runtime answers without validation.
- Lesson: deterministic tools still need confidence and abstention policy.

## FM06: Playbook Context Dilution

- Hypothesis: task-specific markdown playbooks improve data-analysis reliability.
- Observation: first dev20 gate failed because relevant playbooks did not beat
  random/wrong-domain controls.
- Root cause: extra context can distract small models unless the obligation is
  directly tied to a high-confidence failure slice.
- Lesson: procedural advice is not evidence and must beat controls.

## FM07: Correlated Verification

- Observation: primary and verification code can use the same columns, filters,
  literals, and aggregation pattern.
- Risk: the runtime may label agreement as stronger than it really is.
- Fix attempted: evidence-tier split and correlated verification/risk reporting.
- Lesson: independent verification should differ in query semantics, not only in
  wording.

## FM08: Mean And Rounding Risk

- Examples: mean questions with `fillna(0)`, early `round()`, or denominator
  drift.
- Risk: answers look plausible and often pass superficial scalar formatting.
- Current status: detected as semantic risk flags and reported, but not promoted
  as a broad override rule.
- Lesson: numeric answers need denominator and missingness checks.

## FM09: Time Convention Risk

Case: NYC complaint question, "How many complaints were raised at midnight?"

- Observed risk: code can treat midnight as `24` or filter a partial timestamp
  incorrectly.
- Result: `beam_v4` fixed one such dev500 task but also introduced another
  regression, so it was not promoted.
- Lesson: a real bug class is not enough; the selector branch must be net
  positive on fresh validation.

## FM10: Output Format And Null-Like Answers

- Examples: empty answer, `None`, `NaN`, list-like scalar strings.
- Risk: formatting can hide a failed query behind a scalar-looking output.
- Fix attempted: normalization and null-answer audit for strong support.
- Lesson: answer shape is part of evidence quality.
