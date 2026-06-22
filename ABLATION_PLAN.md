# ABLATION_PLAN.md

This file tracks scaffold hypotheses and controlled experiments.

## Ablation principles

Each ablation should change one major variable at a time.

For every ablation, define:

- hypothesis
- baseline
- variant
- benchmark subset
- metric
- expected effect
- cost
- risk
- verdict

## Initial ablation backlog

### A001: Planner before execution

Hypothesis:
Explicit planning improves multi-step task success.

Baseline:
baseline_direct

Variant:
plan_execute

Target benchmarks:
GAIA, custom_reasoning

Primary metrics:
pass@1, invalid output rate, cost per solved task

Status:
planned

### A002: Verifier pass after solution

Hypothesis:
A separate verification pass reduces reasoning and implementation errors.

Baseline:
plan_execute

Variant:
plan_execute_verify

Target benchmarks:
custom_reasoning, SWE-bench, custom_data_analysis

Primary metrics:
pass@1, verifier catch rate, runtime overhead

Status:
planned

### A003: Branch search over solution strategies

Hypothesis:
Generating multiple candidate approaches improves hard abstract reasoning.

Baseline:
plan_execute_verify

Variant:
branch_search

Target benchmarks:
ARC-AGI, custom_reasoning

Primary metrics:
pass@1, cost-normalized score

Status:
planned

### A004: Small-case testing

Hypothesis:
For abstract and algorithmic tasks, constructing toy cases before answering improves correctness.

Baseline:
plan_execute_verify

Variant:
small_case_reasoner

Target benchmarks:
ARC-AGI, custom_reasoning

Primary metrics:
pass@1, reasoning failure rate

Status:
planned

### A005: Researcher-verifier pair

Hypothesis:
Separating solution generation and critique improves robustness.

Baseline:
plan_execute_verify

Variant:
researcher_verifier_pair

Target benchmarks:
GAIA, SWE-bench, custom_reasoning

Primary metrics:
pass@1, error rate, cost per solved task

Status:
planned

### A006: Data-analysis leakage checklist

Hypothesis:
A mandatory leakage and validation checklist improves data-analysis benchmark performance.

Baseline:
baseline_direct

Variant:
data_analysis_checklist

Target benchmarks:
MLE-bench, custom_data_analysis

Primary metrics:
score, leakage detection rate, invalid split rate

Status:
planned

### A007: Expert procedural knowledge cards for data analysis

Hypothesis:
Compact task-triggered expert procedure cards improve data-analysis reliability for small local models by preventing recurring grounding, answer-type, denominator, and verification errors.

Baseline:
data_research_runtime

Variant:
data_research_runtime_expert_cards

Controls:
data_research_runtime_random_expert_cards, data_research_runtime_wrong_domain_expert_cards

Target benchmarks:
DataBench dev50 and dev100

Primary metrics:
accuracy, code_execution_success_rate, independent_verification_pass_rate, evidence_supported_answer_rate, expert_card_injection_rate, avg_expert_context_chars

Expected effect:
Relevant cards should improve or at least not hurt accuracy versus baseline and should outperform random/wrong-domain controls.

Risk:
Small models may be distracted by extra context, and generic advice may not fix concrete schema/value grounding errors.

Status:
implemented_mvp

### A008: Data Research Compiler

Hypothesis:
A deterministic query compiler that enumerates grounded CSV analysis programs improves small-model data-analysis reliability by moving schema/value grounding and candidate execution out of the LLM.

Baseline:
data_research_runtime

Variant:
data_research_runtime_compiler

Controls:
data_python_tool, data_query_compiler_only

Target benchmarks:
DataBench dev50 and dev100

Primary metrics:
accuracy, compiler_applicable_rate, compiler_selection_rate, compiler_execution_success_rate, compiler_supported_accuracy, compiler_llm_agreement_rate, avg_compiler_candidate_count, latency

Expected effect:
Compiler-assisted research runtime should beat or match `data_python_tool` and `data_research_runtime` on dev50 while producing stronger grounded evidence traces.

Risk:
Deterministic templates may overfit DataBench phrasing, over-select low-confidence candidates, or produce correlated false support.

Status:
implemented_v2_guarded

Current gate:
Compiler can confirm runtime answers and flag disagreements, but cannot replace unverified runtime answers until `compiler_supported_accuracy >= 0.5` on DataBench dev100.

### A009: Failed-only data repair

Hypothesis:
A simple alternate pandas repair only on failed/no-code/empty research-runtime evidence can produce small accuracy gains with lower regression risk than broad semantic portfolio arbitration.

Baseline:
data_research_runtime

Variant:
data_research_runtime_failed_only_repair_v1

Controls:
data_research_runtime_portfolio_v2 as experimental comparison only after canary pass

Target benchmarks:
DataBench tail50 and dev100

Primary metrics:
accuracy, failed_only_repair_attempt_rate, failed_only_repair_selected_count, failed_only_true_fix_count, failed_only_regression_count, failed_only_override_accuracy, latency

Expected effect:
Preferred promotion gate is `failed_only_true_fix_count >= 2 * failed_only_regression_count` and accuracy greater than `data_research_runtime` on fresh tail50/dev100.

Risk:
Even failed/no-code cases can have valid verification overrides, so the selector must abstain unless normal runtime evidence remains weak.

Status:
implemented_mvp

### A010: Data-analysis playbook engine

Hypothesis:
Task-specific operational playbooks improve small-model data-analysis reliability by turning curated analysis protocols into concrete prompt obligations, verification checks, and targeted repair triggers.

Baseline:
data_research_runtime

Variant:
data_research_runtime_playbook_v1

Controls:
data_research_runtime_random_playbook_v1, data_research_runtime_wrong_domain_playbook_v1

Target benchmarks:
DataBench dev20 smoke, dev50 development, dev100 validation

Primary metrics:
accuracy, playbook_selection_rate, avg_playbook_context_chars, playbook_obligation_pass_rate, playbook_repair_rate, selected_playbook_frequency, playbook_task_type_counts

Expected effect:
Relevant playbooks should improve or at least not hurt accuracy versus baseline and should beat random/wrong-domain controls on the same subset.

Risk:
Obligations may distract small models or trigger repair too often. Generic scalar/output checks may crowd out more important task-specific checks if ranking is weak.

Status:
implemented_mvp

### A011: Uncertainty-triggered consensus code candidates

Hypothesis:
Running two additional executed pandas candidates only when runtime evidence is weak or semantically suspicious can improve DataBench accuracy more safely than broad portfolio heuristics.

Baseline:
data_research_runtime

Variant:
data_research_runtime_consensus_v1

Controls:
data_research_runtime_portfolio_v2 as experimental comparison; data_research_runtime as the primary baseline

Target benchmarks:
DataBench dev20 smoke, dev50 development, tail50/dev100 validation

Primary metrics:
accuracy, consensus_attempt_rate, consensus_selection_rate, consensus_override_count, consensus_true_fix_count, consensus_regression_count, consensus_override_accuracy, consensus_execution_success_rate, avg_consensus_candidate_count, latency

Expected effect:
Preferred promotion gate is `consensus_true_fix_count > consensus_regression_count`, with accuracy above `data_research_runtime` on fresh tail50/dev100 and manageable latency overhead.

Risk:
Best-of-N candidate generation can add latency and correlated wrong code. The selector must avoid clean multi-support cases and require candidate agreement before overriding risky runtime evidence.

Status:
implemented_mvp

### A012: Portfolio v2 micro-ablations

Hypothesis:
Small isolated guards and verifiers on top of `data_research_runtime_portfolio_v2` can improve accuracy or reduce override regressions more safely than building a broad `portfolio_v3`.

Baseline:
data_research_runtime_portfolio_v2

Variants:
data_research_runtime_portfolio_v2_e1 through data_research_runtime_portfolio_v2_e6

Target benchmarks:
DataBench dev20 smoke, dev50 development, tail50/dev100 validation

Primary metrics:
accuracy, accuracy_delta_vs_portfolio_v2, portfolio_variant_true_fix_count, portfolio_variant_regression_count, portfolio_variant_guard_counts, compiler_selected_accuracy, boolean subset accuracy, sql_verifier_attempt_rate, sql_verifier_agreement_rate, latency ratio

Expected effect:
Each `eN` changes exactly one mechanism. Preferred promotion gate is non-negative accuracy delta versus `portfolio_v2`, true fixes at least twice regressions, and latency ratio no more than 1.25 on dev50/tail50.

Risk:
Micro-guards may only reduce risk without improving accuracy, or may overfit dev50 failure patterns. Do not combine successful `eN` changes into a new portfolio mode until isolated effects are measured on fresh tail50/dev100.

Status:
implemented_mvp

### A013: Risk-triggered executable beam repair

Hypothesis:
For DataBench tasks where runtime evidence is weak, semantically risky, or disagrees with compiler evidence, one extra LLM call that emits multiple independent executable pandas candidates can improve accuracy if selection requires low-risk candidate agreement.

Baseline:
data_research_runtime_portfolio_v2

Variant:
data_research_runtime_beam_repair_v1, data_research_runtime_portfolio_v2_beam_v1

Controls:
data_research_runtime, data_research_runtime_consensus_v1, data_research_runtime_portfolio_v2

Target benchmarks:
DataBench dev20 smoke, dev50 development, fresh tail50/dev100 validation

Primary metrics:
accuracy, beam_attempt_rate, beam_selection_rate, beam_override_count, beam_true_fix_count, beam_regression_count, beam_override_accuracy, beam_execution_success_rate, avg_beam_candidate_count, latency ratio versus portfolio_v2

Expected effect:
Preferred promotion gate is accuracy above `data_research_runtime_portfolio_v2` on fresh validation for `data_research_runtime_portfolio_v2_beam_v1`, `beam_true_fix_count > beam_regression_count`, and interpretable overrides from candidate agreement or compiler agreement. Plain `data_research_runtime_beam_repair_v1` is diagnostic only unless it beats base runtime.

Risk:
Beam search can add latency and produce correlated wrong candidates. The selector must skip clean multi-support runtime evidence, prune candidates with critical semantic risk, and never use target/scoring fields before post-hoc metrics.

Status:
implemented_mvp

Latest dev20 note:
`data_research_runtime_beam_repair_v1` matched base runtime at 0.80 while `data_research_runtime_portfolio_v2` reached 1.00. Root causes were that plain beam did not include portfolio arbitration and Qwen emitted almost-JSON that the beam parser failed to recover. Added robust python_code recovery and `data_research_runtime_portfolio_v2_beam_v1` for the correct v2+beam comparison.

Latest fresh-slice note:
Run `runs/databench_qwen35_tail20_portfolio_beam_v1` evaluated 30 examples. `data_research_runtime_portfolio_v2_beam_v1` beat frozen `portfolio_v2` by 1/30 with `beam_true_fix_count=1` and `beam_regression_count=0`, fixing `databench_059_006_London` by selecting `Westminster` from two agreeing beam candidates. The result is positive but weak: beam attempted 18/30 tasks, selected only 5/30, overrode only 1/30, and had `beam_execution_success_rate=0.37`. Next change should improve schema-grounded beam candidate construction before any larger beam run.

Implementation note:
Added schema-grounded beam prompting and pre-execution schema guards. Beam prompts now include a compact exact-column contract and generated candidates are pruned before execution when they reference unknown dataframe columns via direct subscripts or common pandas column methods such as `groupby`, `sort_values`, `nlargest`, and `dropna(subset=...)`. The first schema-guard run `runs/databench_qwen35_tail30_portfolio_beam_schema_guard` improved from 15/30 to 17/30 over frozen `portfolio_v2` with `beam_true_fix_count=2` and `beam_regression_count=0`, but exposed DataBench header alias mismatches such as `Overall` versus `Overall<gx:number>`. Added target-free alias canonicalization so unique human-readable aliases are rewritten to exact CSV headers before execution. Next evaluation should rerun the same tail30 or a fresh tail50 and check whether `beam_execution_success_rate`, `avg_beam_valid_candidate_count`, and true fixes improve without regressions.

Offline replay after alias canonicalization used `scripts/replay_beam_schema_alias.py` on `runs/databench_qwen35_tail30_portfolio_beam_schema_guard/data_research_runtime_portfolio_v2_beam_v1/predictions.jsonl`. The first replay found 21 schema-error candidates, 21 rewriteable candidates, 13 newly executable candidates, 12 newly valid candidates, and simulated 17/30 to 22/30 with five true fixes and zero regressions versus saved final answers. A follow-up canonicalizer pass added derived dataframe/chained pandas alias rewriting and improved the same replay to 19 newly executable candidates and 16 newly valid candidates, still simulating 17/30 to 22/30 with zero regressions. Treat this as a code-patch validation signal, not a benchmark result. The next live eval should be justified by this replay, not launched blindly.

Live reports now include beam schema activity counters: `beam_schema_grounding_error_count`, `beam_schema_rewrite_count`, `beam_schema_rewrite_candidate_count`, `beam_schema_rewrite_execution_success_count`, `beam_schema_rewrite_valid_count`, and rewrite success/valid rates. Use these to verify whether live beam runs are benefiting from alias canonicalization without manual trace inspection.

Live validation note:
Run `runs/databench_qwen35_tail30_portfolio_beam_canon_v2` compared frozen `data_research_runtime_portfolio_v2` against `data_research_runtime_portfolio_v2_beam_v1` on the same tail30 slice. `portfolio_v2` scored 15/30 and `portfolio_v2_beam_v1` scored 22/30. Beam produced seven true fixes, zero regressions, and one wrong-to-wrong override. Schema alias canonicalization was active: `beam_schema_rewrite_count=34`, `beam_schema_rewrite_candidate_count=21`, `beam_schema_rewrite_execution_success_count=19`, and `beam_schema_rewrite_valid_count=16`. This promotes `portfolio_v2_beam_v1` from mechanism probe to validation candidate; next gate is a fresh tail50/dev100 run, not more tail30 tuning.

Beam v2 implementation note:
Added `data_research_runtime_portfolio_v2_beam_v2` as an isolated extension over `portfolio_v2_beam_v1`. The only intended mechanism change is that v2 may run beam search on clean `primary_and_independent_verification_agree`/`multi_support` answers when the question is a fragile aggregate or grounding shape such as unique count, missingness, mean, rank/common, extreme value, or threshold. Clean multi-support overrides remain guarded: at least two type-valid beam candidates must agree, they must pass a required-operation check for the detected fragile task type, and negated boolean clean-multisupport cases are diagnostic-only. This mode is not validated yet; compare it directly against frozen `portfolio_v2` and `portfolio_v2_beam_v1` on a fresh tail50/dev100 slice before any claim.

Beam v3 implementation note:
Added `data_research_runtime_portfolio_v2_beam_v3` after dev250 selector replay. V3 keeps v2's fragile clean-multisupport beam trigger for diagnostics, but it does not allow beam candidates to override clean `primary_and_independent_verification_agree`/`multi_support` runtime evidence when beam disagrees. Offline replay on saved dev250 predictions showed date normalization plus disabling this override branch would move 205/250 to 209/250 with two true fixes and zero regressions from the beam guard. This is a replay signal, not a live benchmark claim. Next live comparison should include `portfolio_v2_beam_v1`, frozen `portfolio_v2_beam_v2`, and guarded `portfolio_v2_beam_v3`.

Beam v4 implementation note:
After live dev250, `portfolio_v2_beam_v1` remains the current champion at 209/250, while v2 scored 207/250 and v3 scored 208/250. Added `data_research_runtime_portfolio_v2_beam_v4` as a narrow selector guard over v3. V4 keeps v3's diagnostic-only clean-multisupport beam policy and adds `compiler_veto_simple_alternate`: if simple alternate wants to override, but compiler has a type-valid answer that agrees with the current runtime answer and disagrees with the simple alternate, the selector keeps runtime. Offline replay over saved v3 predictions would change two `portfolio_simple_semantic_repair` answers, both true fixes and zero regressions, moving saved v3 from 208/250 to 210/250. This is still replay-only; the next live gate is a fresh 250-example comparison against `portfolio_v2_beam_v1`.

Beam v4 validation note:
Fresh dev500 run `runs/databench_qwen35_dev500_beam_v1_vs_v4_20260620_100642` did not promote v4. `portfolio_v2_beam_v1` and `portfolio_v2_beam_v4` both scored 406/500 (0.812), with v4 slower by +5.35s/problem. Task-level diff was one fix and one regression. Keep v1 as the current champion and treat v4 as diagnostic. Further DataBench work should mine v1's remaining errors rather than stacking more beam selector guards.

### A014: Grounding probe plus step validation tools

Hypothesis:
For DataBench tasks, deterministic schema/value grounding and a fixed step-output contract can improve runtime reliability by forcing the model to expose grounded columns, values, filter row counts, required operations, scalarization, and independent-check intent. Step validation can also make beam triggering more targeted by flagging operation mismatches, zero-row filters, ungrounded values, and missing scalar/boolean outputs.

Baseline:
data_research_runtime_portfolio_v2_beam_v2

Variants:
data_research_runtime_step_tools_v1, data_research_runtime_portfolio_v2_beam_v2_step_tools_v1

Controls:
data_research_runtime_portfolio_v2, data_research_runtime_portfolio_v2_beam_v2

Target benchmarks:
DataBench dev20 smoke, fresh tail50 validation, optional dev100 if tail50 is non-regressive.

Primary metrics:
accuracy, step_outputs_present_rate, step_validation_pass_rate, step_validation_critical_rate, required_operation_pass_rate, zero_row_filter_warning_rate, beam_attempt_rate, beam_true_fix_count, beam_regression_count, beam_override_accuracy, latency ratio versus `portfolio_v2_beam_v2`.

Expected effect:
Preferred promotion gate is that `data_research_runtime_portfolio_v2_beam_v2_step_tools_v1` beats `portfolio_v2_beam_v2` on fresh tail50, or ties accuracy while reducing false multi-support/beam regressions and producing actionable step-validation diagnostics.

Risk:
Small local models may fail to follow the extra `STEP_OUTPUTS_JSON` contract, increasing latency and repair/beam attempts without accuracy gain. Step validation can also be too strict and prune useful candidates. Step artifacts are procedural diagnostics only and must not be treated as correctness evidence.

Status:
rejected_v1

Result:
DataBench dev250 run `runs/databench_qwen35_dev250_step_tools_v1_fresh` rejected the current primary-prompt-injected implementation. `portfolio_v2_beam_v2` scored 205/250, while `portfolio_v2_beam_v2_step_tools_v1` scored 180/250, with 12 fixes, 37 regressions, and latency increasing from 51.7s/problem to 79.2s.

Next variant constraint:
Any future step-tools variant must avoid primary prompt injection and use grounding/step validation only as post-hoc audit or beam-candidate context.

### A015: Multi-support audit for false agreement

Hypothesis:
Many remaining DataBench errors in `data_research_runtime_portfolio_v2_beam_v1` are not due to lack of candidate generation, but due to false agreement: primary, verification, or beam agree on the same wrong grounding/query. A target-free multi-support audit can demote suspicious agreement and trigger one targeted repair only when the agreement has high-risk structural flags.

Baseline:
data_research_runtime_portfolio_v2_beam_v1

Variant:
data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1

Controls:
data_research_runtime_portfolio_v2_beam_v1, existing beam_v4 diagnostic result

Target benchmarks:
Offline replay on saved dev500 predictions before live scoring; DataBench dev20 smoke; dev100/dev250 only if live smoke is non-regressive.

Primary metrics:
accuracy, multisupport_audit_applicable_rate, multisupport_audit_high_risk_rate, multisupport_audit_demotion_rate, multisupport_repair_trigger_rate, multisupport_repair_selected_count, multisupport_audit_true_fix_count, multisupport_audit_regression_count, false_multisupport_remaining_count, latency ratio versus `portfolio_v2_beam_v1`.

Expected effect:
Preferred gate is that high/critical audit captures at least 20% of wrong saved strong-support cases while keeping false positives on correct saved strong-support cases below 20%, then improves live accuracy or reduces false `multi_support` without regressions.

Risk:
Audit flags can be too aggressive and demote correct `False`, zero, max/min, or unique-count answers. Keep rules conservative, use replay before live eval, and do not treat audit artifacts as correctness evidence.

Status:
implemented_mvp

Replay note:
Offline replay on saved dev500 predictions for current champion `portfolio_v2_beam_v1` passed the pre-live gate after calibration. High/critical audit captured 15/60 wrong strong-support cases (25.0%) and flagged 39/341 correct strong-support cases (11.4% false-positive rate). The next gate is a fresh dev20 smoke against `portfolio_v2_beam_v1`; do not claim an accuracy improvement from replay alone.

Dev20 smoke note:
Run `runs/databench_qwen35_dev20_multisupport_audit_v1` was neutral: `portfolio_v2_beam_v1` and `portfolio_v2_beam_v1_multisupport_audit_v1` both scored 18/20. Audit demoted one correct multi-support answer and selected zero repairs, while the remaining wrong multi-support `None` answer was not flagged. Do not scale this exact v1 to dev100 as an accuracy candidate before adding a conservative null/empty-answer strong-support risk flag or otherwise improving live mechanism activity.

v1.1 note:
Implemented `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` as an isolated variant with one additional feature: `null_answer_multisupport_risk`. Offline replay on saved dev500 champion predictions improved high/critical capture from 15/60 wrong strong-support examples (25.0%) to 18/60 (30.0%) while keeping correct strong-support false positives unchanged at 39/341 (11.4%). Next gate is live dev30 against `portfolio_v2_beam_v1` and `multisupport_audit_v1`.

v1.1 dev30 result:
Run `runs/databench_qwen35_dev30_multisupport_audit_v1_1_20260621_151358` was positive. Champion `portfolio_v2_beam_v1` scored 26/30, `multisupport_audit_v1` scored 26/30, and `multisupport_audit_v1_1` scored 27/30. v1.1 fixed `databench_020_002_Titanic` by flagging `null_answer_multisupport_risk` and selecting simple alternate repair from `None` to `female`; zero regressions were observed. Next gate: dev100/dev250 before promotion.

v1.1 dev100 result:
Run `runs/databench_qwen35_dev100_multisupport_audit_v1_1_20260621_162050` was positive. Champion `portfolio_v2_beam_v1` scored 83/100, `multisupport_audit_v1` scored 82/100, and `multisupport_audit_v1_1` scored 84/100. v1.1 again fixed `databench_020_002_Titanic` with zero regressions versus champion, and wrong strong-support count dropped from 9 to 4. Next gate: dev250 comparing champion and v1.1 only.

v1.1 dev250 result:
Run `runs/databench_qwen35_dev250_multisupport_audit_v1_1_20260621_220642` was positive but narrow. Champion `portfolio_v2_beam_v1` scored 209/250 (0.836), while `multisupport_audit_v1_1` scored 210/250 (0.840). It fixed `databench_020_002_Titanic` again with zero regressions and no latency penalty; wrong strong-support count dropped from 23 to 14. Treat v1.1 as the current small validated improvement, but do not add another heuristic without mining the remaining wrong strong-support cluster first.

## Ablation result template

### Ablation ID

### Hypothesis

### Baseline

### Variant

### Benchmark subset

### Controlled variables

### Results

### Error analysis

### Verdict
accepted / rejected / inconclusive

### Next experiment
