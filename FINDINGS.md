# FINDINGS.md

This file stores validated conclusions and reusable insights.

Do not add unsupported guesses.

Use status labels:

- tentative
- validated
- deprecated

## Finding template

### Finding 001: Title

Status: tentative / validated / deprecated

#### Claim
One clear claim.

#### Evidence
Benchmark runs, tests, traces, experiments, or reproduction steps.

#### Limitations
Where the finding may fail.

#### Reusable rule
How future agents should use this finding.

## Initial findings

### Finding 001: Harness improvements require controlled ablations

Status: validated

#### Claim
Agent scaffold changes should be evaluated using controlled ablations rather than subjective impressions.

#### Evidence
Without fixed benchmark subset, model, tools, scoring, and seed/randomness policy, performance changes cannot be attributed to the scaffold change.

#### Limitations
Small benchmark subsets may be noisy.

#### Reusable rule
Every harness improvement must define a baseline, changed variable, metric, and evaluation subset.

### Finding 002: Failed-only repair did not explain tail50 gain

Status: tentative

#### Claim
On the fresh DataBench tail50 run, `data_research_runtime_failed_only_repair_v1` scored one task above base runtime, but the failed-only selector selected zero repairs, so the observed gain should not be attributed to the failed-only repair module.

#### Evidence
Tail50 run `runs/databench_qwen35_tail50_failed_only_repair_v1`: base `data_research_runtime` accuracy 0.58, failed-only accuracy 0.60, `failed_only_repair_selected_count=0`, `failed_only_true_fix_count=0`, `failed_only_regression_count=0`. Task diff showed one win on `databench_069_007_Fifa` from normal runtime variation/verification path, not failed-only selection.

#### Limitations
Single tail50 run with local model variance. Needs repeated or larger validation before deciding whether to remove the mode.

#### Reusable rule
Do not promote a scaffold mode unless the measured improvement is caused by the scaffold-specific selection/action fields, not incidental model variance.

### Finding 003: Portfolio v2 produced a positive fresh tail50 signal

Status: tentative

#### Claim
On the fresh DataBench tail50 run, `data_research_runtime_portfolio_v2` beat base runtime by 3/50 with three actual portfolio overrides and zero observed override regressions.

#### Evidence
Tail50 run `runs/databench_qwen35_tail50_failed_only_repair_v1`: base `data_research_runtime` accuracy 0.58, `data_research_runtime_portfolio_v2` accuracy 0.64, `portfolio_override_count=3`, `portfolio_override_accuracy=1.0`, `portfolio_regression_count=0`. Fixed tasks: `databench_052_006_London`, `databench_075_008_Tornados`, and `databench_095_010_ECommerce`.

#### Limitations
One 50-example validation slice. The mode is slower and still heuristic; needs dev100/dev250 confirmation and canary monitoring before public accuracy claims.

#### Reusable rule
Portfolio-style arbitration can be kept as experimental only when task-level override accounting shows true fixes exceeding regressions on fresh slices.

### Finding 004: Playbook v1 did not pass the dev20 control gate

Status: tentative

#### Claim
The first playbook engine implementation should not be promoted or run on larger subsets yet, because relevant playbooks underperformed the base runtime and both playbook controls on DataBench dev20.

#### Evidence
User-provided DataBench dev20 run: `data_research_runtime` accuracy 0.90, `data_research_runtime_playbook_v1` 0.80, `data_research_runtime_random_playbook_v1` 0.85, and `data_research_runtime_wrong_domain_playbook_v1` 0.80. Relevant playbooks also increased latency from 28.4s/problem to 38.3s/problem, increased repair attempts from 0.15 to 0.40, and reduced independent verified accuracy from 0.45 to 0.25.

#### Limitations
Only 20 examples, and no task-level prediction diff was available in this review. Local model variance can move individual tasks, but failing both controls is enough to block promotion.

#### Reusable rule
Do not scale a prompt/playbook scaffold unless relevant context beats random and wrong-domain controls on the same subset and does not materially increase repair churn without accuracy gain.

### Finding 005: Portfolio-plus-beam improves tail30 after schema alias canonicalization

Status: validated

#### Claim
`data_research_runtime_portfolio_v2_beam_v1` can produce real task-level gains over frozen `portfolio_v2` on the DataBench tail30 slice when beam candidates are schema-grounded and DataBench header aliases are canonicalized before execution.

#### Evidence
Run `runs/databench_qwen35_tail20_portfolio_beam_v1` contains 30 examples. `data_research_runtime_portfolio_v2` scored 15/30 accuracy, while `data_research_runtime_portfolio_v2_beam_v1` scored 16/30. Beam accounting reported `beam_override_count=1`, `beam_true_fix_count=1`, `beam_regression_count=0`, and `beam_override_accuracy=1.0`. The fixed task was `databench_059_006_London`: portfolio answered `Greater London, England, United Kingdom`, while two beam candidates independently selected `Westminster`, matching the target. However, beam attempted on 18/30 tasks, selected on only 5/30, overrode on only 1/30, and had `beam_execution_success_rate=0.37`; many failed FIFA cases used wrong column names.

After adding schema-grounded beam prompting and pre-execution schema guards, run `runs/databench_qwen35_tail30_portfolio_beam_schema_guard` scored `portfolio_v2` at 15/30 and `portfolio_v2_beam_v1` at 17/30. Beam accounting reported `beam_override_count=2`, `beam_true_fix_count=2`, `beam_regression_count=0`, and `beam_override_accuracy=1.0`. Fixed tasks were `databench_066_007_Fifa` (`684` to `683` unique clubs) and `databench_069_007_Fifa` (`None` to `England`). The run also exposed a remaining grounding issue: DataBench raw headers include suffixes like `Overall<gx:number>`, while generated beam candidates often use aliases like `Overall`.

Offline replay with `scripts/replay_beam_schema_alias.py` on the saved schema-guard predictions found 21 schema-pruned candidates, all 21 rewriteable through unique alias canonicalization, initially yielding 13 newly executable candidates and 12 newly valid candidates. After extending alias canonicalization to derived dataframe variables and chained pandas expressions, the same replay produced 19 newly executable candidates and 16 newly valid candidates, with only two remaining failures. Simulated selector replay improved the old beam run from 17/30 to 22/30 with five post-hoc true fixes and zero regressions versus the saved final answers. This is not a benchmark claim because it reuses saved model-generated code and post-hoc targets, but it is strong evidence that alias canonicalization is worth validating live.

Live validation run `runs/databench_qwen35_tail30_portfolio_beam_canon_v2` reproduced the replay signal: frozen `portfolio_v2` scored 15/30, while `portfolio_v2_beam_v1` scored 22/30. Beam accounting reported `beam_override_count=8`, `beam_true_fix_count=7`, `beam_regression_count=0`, `beam_override_accuracy=0.875`, `beam_schema_rewrite_count=34`, `beam_schema_rewrite_candidate_count=21`, `beam_schema_rewrite_execution_success_count=19`, and `beam_schema_rewrite_valid_count=16`. Fixed tasks included `databench_061_007_Fifa`, `063`, `064`, `066`, `068`, `069`, and `070`; `databench_062_007_Fifa` was a wrong-to-wrong beam selection, not a regression from a correct baseline answer.

#### Limitations
Only a 30-example tail slice. The result is validated for this slice and mechanism, not yet a general DataBench claim. Runtime increased materially versus `portfolio_v2`, and larger fresh validation is still needed before public accuracy claims.

#### Reusable rule
Do not increase beam width or run larger expensive evaluations until beam candidate generation is better grounded in exact schema/value summaries and unique human-readable aliases are canonicalized to exact CSV headers. Before rerunning expensive live evals, use offline replay on saved traces to verify that code/runtime patches create newly executable candidates and plausible selector changes.

### Finding 006: Step-tools prompt injection hurts DataBench accuracy at scale

Status: validated

#### Claim
Injecting the grounding/step-plan/`STEP_OUTPUTS_JSON` contract into the primary and verification prompts is harmful for the current Qwen3.5 DataBench runtime. Step validation is useful as a diagnostic risk signal, but `data_research_runtime_portfolio_v2_beam_v2_step_tools_v1` should not be promoted as an accuracy mode.

#### Evidence
Run `runs/databench_qwen35_dev250_step_tools_v1_fresh` compared `data_research_runtime_portfolio_v2_beam_v2` against `data_research_runtime_portfolio_v2_beam_v2_step_tools_v1` on 250 examples. Baseline beam v2 scored 205/250 accuracy (0.82); step-tools combined scored 180/250 accuracy (0.72), a -25 task regression. Task-level comparison found 12 fixes and 37 regressions. Latency increased from 51.7s/problem to 79.2s/problem. Step-tools produced `step_validation_critical_rate=0.632`, `step_outputs_present_rate=0.704`, and `step_validation_pass_rate=0.368`, indicating the contract was both noisy and hard for the model to follow.

#### Limitations
This finding applies to the current implementation that injects step tools into primary/verification/beam prompts. It does not rule out a softer post-hoc audit mode that keeps primary solving unchanged and uses grounding/step validation only to trigger repair or beam.

#### Reusable rule
Do not add procedural prompt contracts to the primary data-analysis solver unless a same-subset control shows improved accuracy and format/code execution stability. Prefer post-hoc validators and targeted beam triggers over broad primary-prompt burden.

### Finding 007: Clean multi-support beam overrides are risky on dev250

Status: tentative

#### Claim
For the current DataBench `portfolio_v2_beam_v2` selector, letting beam candidates override clean `primary_and_independent_verification_agree`/`multi_support` runtime evidence is not justified by saved dev250 replay. The safer policy is to keep this branch diagnostic-only unless future fresh validation shows true fixes without regressions.

#### Evidence
Offline replay with `scripts/replay_data_selector_policies.py` on `runs/databench_qwen35_dev250_step_tools_v1_fresh/data_research_runtime_portfolio_v2_beam_v2/predictions.jsonl` showed that rescoring with date normalization gives 207/250. Replaying a target-free policy that disables `beam_fragile_clean_multisupport_agree` overrides gives 209/250, changing four rows, fixing two wrong answers, and causing zero regressions. The two other changed rows were date-format equivalents already handled by the new scorer normalization.

#### Limitations
This is an offline replay over saved predictions, not a fresh model run. It validates the selector-policy direction but not the final live benchmark score of `data_research_runtime_portfolio_v2_beam_v3`.

#### Reusable rule
Do not allow a new candidate lane to override independently verified runtime evidence unless task-level replay or fresh validation shows the override branch has true fixes exceeding regressions. Prefer diagnostic-only mode for clean multi-support disagreement.

### Finding 008: Beam v1 remains the live winner; v4 did not improve dev500

Status: validated

#### Claim
`data_research_runtime_portfolio_v2_beam_v1` remains the best current DataBench mode. `beam_v4` fixed a real selector failure, but on dev500 it tied accuracy with v1, increased latency, and did not justify promotion.

#### Evidence
Run `runs/databench_qwen35_dev250_beam_v3_guarded_20260619_214028`: `portfolio_v2_beam_v1` scored 209/250 (0.836), `portfolio_v2_beam_v2` scored 207/250 (0.828), and `portfolio_v2_beam_v3` scored 208/250 (0.832). Task-level comparison versus v1 found v2 regressed two tasks through `beam_fragile_clean_multisupport_agree`; v3 removed those beam regressions but still lost one task versus v1 through `portfolio_simple_semantic_repair`. Offline replay over saved v3 predictions suggested that a compiler-veto-simple-alternate guard could move saved v3 from 208/250 to 210/250.

Fresh dev500 run `runs/databench_qwen35_dev500_beam_v1_vs_v4_20260620_100642`: `portfolio_v2_beam_v1` and `portfolio_v2_beam_v4` both scored 406/500 (0.812). Task-level comparison found one v4 fix and one v4 regression, with v4 slower by +5.35 seconds/problem. V4 guard fired three times, but the net result was neutral.

#### Limitations
This finding applies to the current Qwen3.5/DataBench setup and current implementation. It does not rule out a future targeted fix based on a new high-impact error category.

#### Reusable rule
Do not promote replay-positive selector guards unless a fresh live ablation beats the current champion or ties with lower latency and fewer regressions. For now, use `portfolio_v2_beam_v1` as the accuracy baseline and stop broad beam-selector stacking.

### Finding 009: False multi-support is a measurable remaining DataBench failure class

Status: validated

#### Claim
For the current DataBench champion, many errors have strong-looking evidence, so further accuracy work should prioritize evidence calibration and false-agreement audits before adding broader beam width or more prompt context.

#### Evidence
Offline replay over `runs/databench_qwen35_dev500_beam_v1_vs_v4_20260620_100642/data_research_runtime_portfolio_v2_beam_v1/predictions.jsonl` found 401 strong-support examples and 60 wrong strong-support examples. The calibrated `multisupport_audit_v1` high/critical gate captured 15/60 wrong strong-support cases (25.0%) while flagging 39/341 correct strong-support cases (11.4% false-positive rate), passing the pre-live replay gate.

Follow-up replay for `multisupport_audit_v1_1`, which adds only `null_answer_multisupport_risk`, captured 18/60 wrong strong-support cases (30.0%) while still flagging 39/341 correct strong-support cases (11.4%). The extra capture came without increasing saved-run false positives, but still requires live dev30/dev100 validation.

Live validation then confirmed a small positive effect for the null-answer rule. `multisupport_audit_v1_1` scored 27/30 vs 26/30 on dev30, 84/100 vs 83/100 on dev100, and 210/250 vs 209/250 on dev250 against `portfolio_v2_beam_v1`, with zero observed regressions in these comparisons. The repeated true fix was `databench_020_002_Titanic`, where the champion selected `None` under strong multi-support and v1.1 repaired it to `female`. On dev250, wrong strong-support count dropped from 23 to 14.

#### Limitations
The accuracy improvement is narrow and repeatedly comes from one known null-like false-agreement case in the current ordered subsets. It validates the audit direction and one concrete repair rule, but it is not evidence of a broad reasoning breakthrough.

#### Reusable rule
Before adding another candidate-generation mode, inspect whether existing wrong answers already have `multi_support`. If yes, improve evidence calibration and repair triggers first, and require replay false-positive checks before live scoring.

### Finding 010: Sub-measurement accuracy deltas should become case studies, not headline claims

Status: validated

#### Claim
When a scaffold changes aggregate DataBench accuracy by only one task on a
250-example subset, the result should not be sold as a broad accuracy
breakthrough. It is more valuable as trace-level evidence about a specific
failure mode.

#### Evidence
`multisupport_audit_v1_1` scored 210/250 versus 209/250 for
`portfolio_v2_beam_v1` on DataBench dev250. The fix was real and non-regressive,
but the aggregate delta was +0.4pp, below rough sampling uncertainty for 250
tasks. The fixed case repeatedly illustrated false multi-support on a null-like
category answer.

#### Limitations
This does not mean the module is useless. It remains a useful diagnostic/audit
case study and can be retained as the frozen local champion.

#### Reusable rule
Use small aggregate gains as failure-analysis artifacts unless they clear a
predeclared promotion gate: larger same-subset lift, multiple true fixes with
low regressions, or meaningful latency/tool reduction.

### Finding 011: DataBench gains are dominated by execution and candidate selection, not raw data-summary prompting

Status: validated

#### Claim
On the 200-task local DataBench CSV-QA subset, merely showing the model a
schema/sample/stats summary without an answer contract or tools did not produce
accepted answers. The main accuracy gains came from strong output framing,
pandas execution, research-runtime verification, and portfolio/beam candidate
selection.

#### Evidence
DataBench200 ladder with Qwen3.5-4B: `data_raw_with_data` scored 0/200,
`data_strong_prompt` scored 72/200, `data_python_tool` scored 133/200,
`data_research_runtime` scored 145/200, `portfolio_v2_beam_v1` scored 165/200,
and `multisupport_audit_v1_1` scored 166/200.

#### Limitations
The raw-with-data mode intentionally lacks an output contract and tool access,
so it is a lower-bound baseline rather than a fair agent baseline.

#### Reusable rule
For data-analysis tasks, public results should report a staged ladder that
separates prompt framing, executable tool use, verification, candidate
selection, and audit layers. Do not use no-data or instructionless baselines as
the main headline without explaining what they measure.
