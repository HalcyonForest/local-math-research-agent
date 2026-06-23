# RESEARCH_LOG.md

This file is the chronological memory of the project.

Use it to record substantial tasks, experiments, benchmark runs, implementation attempts, failures, and next steps.

### 2026-06-22 — Packaging sprint for hiring artifact

#### Task
Stop DataBench micro-optimization as the primary work and package the current
project as a reproducible local research-agent eval harness.

#### Capability targeted
Evaluation / observability / reproducibility / interview positioning.

#### Context loaded
Read the project workflow skill, README, current findings, decisions, recent
research log entries, existing DataBench reports, and the dev250 champion
prediction schema.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Reworked README, added public results/failure/reproducibility/interview docs,
added MATH and DataBench report summaries, created trace cards, added a static
DataBench trace viewer, added packaging Makefile targets, and added public-doc
tests.

#### Results
The project now foregrounds the strongest hiring signal: controlled ablations,
trace observability, reproducibility, target-leak discipline, and honest
negative results. The DataBench audit v1.1 result is framed as a false-consensus
case study rather than a statistically meaningful aggregate accuracy gain.
Focused docs/tooling tests passed, the target-leak/audit safety tests passed,
and the dev250 static trace viewer plus comparison report were generated.

#### Error categories
E11 test/eval failure risk, E13 overfitting risk, E15 cost/runtime failure.

#### Decision
Freeze `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` as
the current local DataBench champion for public positioning, while pausing
further DataBench micro-optimization unless a new hypothesis clears the stop
rule.

#### Next steps
Use the packaged README/docs/trace cards as the public project surface. Do not
resume DataBench accuracy work unless a new hypothesis clears the documented
stop rule.

## Template

### YYYY-MM-DD — Task title

#### Task
What was attempted.

#### Capability targeted
Research / abstract reasoning / data analysis / coding / tool use / benchmark adapter / evaluation.

#### Context loaded
Files, memory, benchmark docs, code, or previous runs inspected.

#### Agents used
Which agents were spawned or simulated.

#### Actions
Commands run, experiments performed, files edited.

#### Results
Metrics, failures, observations, traces, outputs.

#### Error categories
Failure modes from ERROR_TAXONOMY.md.

#### Decision
What changed because of this.

#### Next steps
Smallest valuable follow-up.

### 2026-06-23 — Packaged final MATH500 and DataBench200 result ladders

#### Task
Update public project packaging after the DataBench200 `data_raw_with_data`
baseline finished.

#### Capability targeted
Evaluation / reproducibility / public benchmark reporting.

#### Context loaded
Loaded project memory, findings, decisions, harness design, benchmark registry,
eval protocol, error taxonomy, ablation plan, contamination policy, recent
research log entries, README, docs/results, and existing public reports.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added `data_raw_with_data` as a baseline mode that sees schema/sample/stats but
has no tool execution, strong answer contract, research artifacts, verification,
compiler, portfolio, or beam. Updated README, docs/results, math report, and
DataBench report to show two staged ladders: MATH500 and DataBench200.

#### Results
MATH500 Qwen3.5-4B ladder: raw `bare` 83/500, `strong_prompt` 79/500,
`full_tools_no_repair` 121/500, `full_tools_direct_repair` 101/500, and
`adaptive_tools_or_minimal_strategy` 138/500. DataBench200 ladder:
`data_raw_with_data` 0/200, `data_strong_prompt` 72/200, `data_python_tool`
133/200, `data_research_runtime` 145/200, `portfolio_v2_beam_v1` 165/200, and
`multisupport_audit_v1_1` 166/200.

#### Error categories
E06 parsing/output-format failure, E09 verification failure, E11 evaluation
workflow risk, E12 data-analysis failure.

#### Decision
Public claims should use staged ladders and avoid selling the small
multi-support audit delta as a broad aggregate accuracy breakthrough.

#### Next steps
Use the new README/results tables for the GitHub project and resume bullet;
avoid further DataBench micro-optimization unless a new failure slice clears a
predeclared promotion gate.

### 2026-06-15 — Permanent agent harness research structure setup

#### Task
Create the durable repository-level memory, protocol, benchmark registry, custom agent, and skill structure for AI agent harness research.

#### Capability targeted
Benchmark adapter / evaluation / research workflow / scaffold improvement.

#### Context loaded
Inspected repository state and confirmed the requested root memory/protocol files, `.codex/config.toml`, `benchmarks/registry.yaml`, and `tests/test_project_structure.py` were missing before setup.

#### Agents used
Main implementation agent.

#### Actions
Created additive memory/protocol documents, project-local Codex agent definitions, an agent-harness research-loop skill, benchmark/experiment directory skeletons, `src/harness` package skeleton, and project-structure tests.

#### Results
The repository now has a permanent operating structure for benchmark-driven agent harness research.

#### Error categories
None.

#### Decision
Future substantial work should load project memory and use benchmark-driven workflow discipline.

#### Next steps
Use the structure to design the next controlled ablation for DataBench deterministic data probing.

### 2026-06-15 — Expert procedural knowledge cards MVP

#### Task
Add a compact expert-card scaffold for data-analysis tasks with relevant, random, and wrong-domain controls.

#### Capability targeted
Data analysis / tool use / self-verification / ablation-driven scaffold improvement.

#### Context loaded
Loaded project memory/protocol files and inspected the current DataBench runtime, metrics, reports, tests, and prior dev50 failure profile.

#### Agents used
Main implementation agent, following the agent-harness-research-loop workflow.

#### Actions
Added a target-free expert card retrieval module, new data-analysis modes for relevant/random/wrong-domain expert cards, metrics/report fields for expert-card context, and tests covering retrieval controls and runtime integration.

#### Results
Focused tests passed: `16 passed` for data-analysis runtime and fake ablation coverage.

#### Error categories
E09 verification risk and E12 data-analysis failure are the main target failure modes. One trigger bug was caught by tests: a boolean card initially matched `what is` numeric/category questions too broadly and was fixed.

#### Decision
Expert cards are procedural context only, not evidence. They must be evaluated against random and wrong-domain controls before claiming benefit.

#### Next steps
Run DataBench dev10/dev50 comparing `data_research_runtime`, `data_research_runtime_expert_cards`, `data_research_runtime_random_expert_cards`, and `data_research_runtime_wrong_domain_expert_cards`.

### 2026-06-15 — Data Research Compiler MVP

#### Task
Implement a target-free deterministic query compiler for CSV/data-analysis tasks.

#### Capability targeted
Data analysis / tool use / self-verification / benchmark-driven scaffold improvement.

#### Context loaded
Loaded project memory/protocol files, current data-analysis runtime, prior DataBench dev50 failures, and verifier/contamination-guard critique.

#### Agents used
Main implementation agent plus two read-only subagents: failure mining/error analysis and verifier/contamination guard.

#### Actions
Added query candidate compilation, candidate execution, compiler evidence selection, compiler artifacts, compiler metrics/report fields, and new modes `data_query_compiler_only` and `data_research_runtime_compiler`.

#### Results
Focused tests passed: `22 passed` across compiler unit tests, data-analysis runtime tests, and fake data ablation.

#### Error categories
Targets E01, E06, E08, E09, and E12. Main known risk is correlated deterministic false support, so compiler agreement alone is not treated as independent multi-support.

#### Decision
Compiler is a separate deterministic evidence lane. It must not use target answers or hidden metadata for solving.

#### Next steps
Run DataBench dev10, then dev50 if dev10 looks sane, comparing `data_python_tool`, `data_research_runtime`, `data_query_compiler_only`, and `data_research_runtime_compiler`.

### 2026-06-16 — Data baseline mode cache

#### Task
Add persistent caching for stable data-analysis baseline modes so repeated DataBench ablations do not recompute unchanged baselines.

#### Capability targeted
Evaluation / benchmark runner efficiency / reproducibility.

#### Context loaded
Loaded project memory and inspected `data_analysis/runtime.py`, data metrics/report writing, fake data ablation tests, and current DataBench run behavior.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added a keyed persistent cache for `data_strong_prompt` and `data_python_tool`. Cache keys include mode, model/config fields, dataset manifest fingerprint, task IDs, and CSV file fingerprints. Cache hits materialize predictions, traces, metrics, summary, and reports into the requested run directory without invoking the model.

#### Results
Full test suite passed: `157 passed`.

#### Error categories
Targets E15 cost/runtime failure and E11 eval friction. Main risk is stale cache if baseline prompt semantics change without bumping cache version.

#### Decision
Stable baseline modes can be cached across runs as long as cache keys bind model, dataset, and runtime-relevant config.

#### Next steps
Use cached `data_strong_prompt` and `data_python_tool` for future DataBench dev100/dev500 runs while iterating on research/compiler modes.

### 2026-06-16 — Interrupt-safe baseline cache recovery

#### Task
Fix baseline caching after interrupted ablation runs.

#### Capability targeted
Evaluation / runtime efficiency / reproducibility.

#### Context loaded
Inspected `.cache/data_baseline_modes`, completed DataBench run outputs, and the data-analysis runner cache path.

#### Agents used
Main implementation agent.

#### Actions
Added recovery from already completed `runs/*/{mode}/predictions.jsonl` directories for `data_strong_prompt` and `data_python_tool`. Recovery validates task IDs, mode, model when present, prediction count, and referenced data files before importing outputs into persistent cache.

#### Results
Full test suite passed: `158 passed`. Real dev500 `data_python_tool` output was successfully recovered into cache from the previous overnight run.

#### Error categories
E11 test/eval friction and E15 cost/runtime failure.

#### Decision
Baseline cache must survive user interruptions by importing completed mode outputs, not only by writing cache at the end of a normal mode run.

#### Next steps
Use a fresh output directory for future ablations; completed baseline modes should now be recovered or cached instead of recomputed.

### 2026-06-16 — DataBench eval validity and evidence calibration pass

#### Task
Make DataBench results more defensible before running larger compiler evaluations.

#### Capability targeted
Evaluation validity / data-analysis runtime reliability / self-verification calibration.

#### Context loaded
Loaded project memory/protocol files and inspected data-analysis loader, runtime, metrics, reports, query compiler, DataBench subsets, and existing unit/integration tests.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Flattened nested DataBench metadata so `metadata.type` drives target-free expected answer typing. Added immutable mode output checks, `run_manifest.json`, scalar answer normalization, targeted repair after failed/no-code/type-mismatch primary code, correlated verification demotion, split evidence metrics, and conservative compiler v2 thresholds/intents.

#### Results
Focused tests passed: `30 passed`. Full suite passed: `164 passed`. DataBench dev50/dev100/dev500 metadata type mismatch count is now `0`.

#### Error categories
Targets E06 output-format failure, E09 verification failure, E11 eval failure, E12 data-analysis failure, and E15 runtime/cost failure.

#### Decision
Compiler evidence should confirm or flag runtime answers, but should not replace an unverified runtime answer unless future dev100 evidence shows high compiler-supported accuracy.

#### Next steps
Run DataBench dev20/dev50 with `data_python_tool`, `data_research_runtime`, `data_query_compiler_only`, and `data_research_runtime_compiler`; only run dev100 after dev50 shows no validity regressions.

### 2026-06-16 — DataBench dev20 validity smoke analysis

#### Task
Analyze `databench_qwen35_dev20_validity_v1` after the eval-validity pass.

#### Capability targeted
Data analysis / evidence calibration / compiler integration.

#### Context loaded
Inspected metrics and per-task predictions for `data_python_tool`, `data_research_runtime`, `data_query_compiler_only`, and `data_research_runtime_compiler`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Compared per-task correctness and evidence basis. Identified that `data_research_runtime` scored 16/20 while `data_research_runtime_compiler` scored 13/20. Compiler-only selected 9/20 answers with 7 correct, but runtime compiler regressions were mostly from solver/code generation instability, not compiler replacing answers.

#### Results
`data_research_runtime`: 0.80 accuracy, 0.60 independent-verified accuracy, 3 correlated verification demotions. `data_query_compiler_only`: 0.35 accuracy, 0.778 accuracy among selected compiler answers. `data_research_runtime_compiler`: 0.65 accuracy and worse than base research runtime.

#### Error categories
E09 verification failure and E15 context/runtime overhead. The main suspected issue is compiler artifact context interfering with the LLM solver prompt.

#### Decision
Keep compiler artifacts in traces/reports, but do not inject compiler artifacts into the main solver prompt for `data_research_runtime_compiler`.

#### Next steps
Rerun dev20 with a fresh output directory and compare whether `data_research_runtime_compiler` returns to parity with `data_research_runtime` while preserving compiler diagnostic metrics.

### 2026-06-16 — DataBench dev20 validity v2 passed compiler-interference gate

#### Task
Review `databench_qwen35_dev20_validity_v2` after removing compiler artifacts from the solver prompt.

#### Capability targeted
Data analysis / compiler integration / eval gating.

#### Context loaded
Inspected attached run metrics, `run_manifest.json`, and per-task prediction diffs across `data_python_tool`, `data_research_runtime`, `data_query_compiler_only`, and `data_research_runtime_compiler`.

#### Agents used
Main implementation agent.

#### Actions
Verified that `data_research_runtime_compiler` no longer regresses against `data_research_runtime` on dev20. Checked manifest task counts and contamination flag.

#### Results
`data_research_runtime` and `data_research_runtime_compiler` both scored 16/20. `data_research_runtime_compiler` had `compiler_supported_accuracy=0.556`, `compiler_runtime_agreement_accuracy=0.20`, and no per-task regressions against base research runtime. Manifest exists with 20 predictions per mode and `targets_in_runtime=false`.

#### Error categories
E09 verification failure remains relevant. E15/context overhead from compiler prompt injection appears mitigated on dev20.

#### Decision
Proceed to DataBench dev50 with the same four modes before any dev100 run.

#### Next steps
Run dev50 and compare whether compiler mode stays at parity or improves diagnostics without hurting `data_research_runtime`.

### 2026-06-16 — DataBench dev50 validity v1 passed parity gate

#### Task
Review `databench_qwen35_dev50_validity_v1` after dev20 compiler-interference fix.

#### Capability targeted
Data analysis / compiler evidence / validation gating.

#### Context loaded
Inspected attached dev50 metrics, per-task predictions, compiler-selected accuracy by intent, and `run_manifest.json`.

#### Agents used
Main implementation agent.

#### Actions
Compared `data_research_runtime_compiler` against `data_research_runtime` and checked for task-level regressions/wins.

#### Results
`data_research_runtime` and `data_research_runtime_compiler` both scored 0.76 accuracy on 50 examples. There were 0 task-level regressions and 0 task-level wins for compiler runtime versus base research runtime. Compiler-only selected 31/50 answers with 16 correct (`compiler_supported_accuracy=0.516`). Runtime compiler selected 31/50 compiler answers with 20 correct (`compiler_supported_accuracy=0.645`) and improved `independent_verified_accuracy` from 0.56 to 0.64.

#### Error categories
E09 verification failure remains active. Compiler still has weak intent families, especially count/filter and some arg/unique cases in compiler-only mode.

#### Decision
Proceed to DataBench dev100 as validation. Current honest claim is parity in accuracy plus stronger evidence diagnostics, not a confirmed accuracy improvement from compiler.

#### Next steps
Run dev100 with the same four modes. If dev100 preserves parity and compiler-supported accuracy stays above 0.5, keep compiler as a guarded diagnostic/confirmation lane.

### 2026-06-16 — Implemented DataBench portfolio arbiter v1

#### Task
Add an accuracy-focused DataBench mode that can override weak or semantically suspicious runtime evidence without using targets.

#### Capability targeted
Data analysis / tool-use reliability / evidence calibration / semantic repair.

#### Context loaded
Read the data runtime, compiler, metrics, reports, prior dev20/dev50 run notes, and current DataBench failure patterns.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added `data_research_runtime_portfolio_v1`, semantic risk checks, simple alternate pandas repair, portfolio override fields, portfolio metrics, report sections, and a tail-slice script for examples 51-100 from DataBench dev100.

#### Results
Focused tests passed: 40/40. Full test suite passed: 174/174. Created `data/databench_subsets/tail50/tasks.jsonl` with 50 validation tasks from dev100 rows 51-100.

#### Error categories
Targets E06 output-format/type errors, E08 computation/data-analysis errors, and E09 verification false confidence. No validated accuracy finding yet.

#### Decision
Treat portfolio v1 as a new ablation mode. Do not claim improvement from dev50 replay; validate on tail50 before reporting accuracy gains.

#### Next steps
Run tail50 comparing `data_research_runtime`, `data_research_runtime_compiler`, and `data_research_runtime_portfolio_v1`; inspect override true fixes versus regressions.

### 2026-06-16 — DataBench dev20 portfolio v1 smoke result and metric correction

#### Task
Review attached DataBench dev20 portfolio run and correct any misleading metrics.

#### Capability targeted
Data analysis / evidence calibration / portfolio selector validation.

#### Context loaded
Read attached dev20 metrics for `data_python_tool`, `data_research_runtime`, `data_research_runtime_compiler`, and `data_research_runtime_portfolio_v1`.

#### Agents used
Main implementation agent.

#### Actions
Identified that `compiler_supported_accuracy` was incorrectly computed from final selected-answer correctness, which inflated compiler accuracy in portfolio mode. Updated metrics to score `compiler_answer` against target post-hoc, added a unit test, and recomputed saved metrics for `runs/databench_qwen35_dev20_portfolio_v1`.

#### Results
After recomputation: `data_research_runtime_portfolio_v1` remains 20/20 accuracy on dev20 with 4 overrides and 0 regressions. Compiler selected-answer accuracy is correctly reported as 7/9 = 0.778, not 1.0. Full test suite passed: 175/175.

#### Error categories
E11 test/eval failure: misleading aggregate metric. The runtime result was unchanged, but the compiler diagnostic metric needed correction.

#### Decision
Proceed to tail50 validation before claiming portfolio accuracy improvement. Do not use dev20/dev50 replay as final evidence.

#### Next steps
Run DataBench tail50 with `data_python_tool`, `data_research_runtime`, `data_research_runtime_compiler`, and `data_research_runtime_portfolio_v1`; inspect true override fixes vs regressions.

### 2026-06-16 — Tail50 portfolio v1 failed gate; implemented portfolio v2 policy

#### Task
Review DataBench tail50 validation output for portfolio v1 and tighten the selector policy.

#### Capability targeted
Data analysis / evidence calibration / guarded answer arbitration.

#### Context loaded
Read attached tail50 metrics and inspected per-task predictions for base runtime, compiler runtime, and portfolio runtime.

#### Agents used
Main implementation agent following the research-loop workflow.

#### Actions
Classified portfolio v1 overrides. Found 5 overrides: 3 correct and 2 regressions, with final accuracy 0.58 versus base research runtime 0.60. Fixed two policy issues: no-op equivalent answers are no longer counted as overrides, and compiler cannot override correlated verification unless simple alternate agrees with compiler. Added simple-alternate fallback for `llm_or_failed_code` and a negated-boolean semantic risk flag. Versioned the updated policy as `data_research_runtime_portfolio_v2`.

#### Results
Saved-output replay estimate for v2 on the same tail50 portfolio predictions is 32/50 = 0.64, versus base runtime 30/50 = 0.60. This is only an estimate; a fresh v2 tail50 run is required. Full test suite passed: 180/180.

#### Error categories
E09 verification false confidence, E11 misleading ablation result if v1 were reported as success, E06 no-op override accounting.

#### Decision
Do not claim portfolio v1 improvement. Use `data_research_runtime_portfolio_v2` for the next validation run.

#### Next steps
Run tail50 with `data_research_runtime`, `data_research_runtime_compiler`, and `data_research_runtime_portfolio_v2`; inspect override fixes and regressions before any dev100/dev500 claim.

### 2026-06-17 — Failed-only repair mode and canary replay harness

#### Task
Stop broad heuristic stacking after portfolio instability and add a lower-risk DataBench accuracy mode plus failure replay guard.

#### Capability targeted
Data analysis / tool-use reliability / evidence calibration / regression prevention.

#### Context loaded
Read project memory/protocol files, recent DataBench run log entries, data runtime, metrics, reports, semantic checks, and data ablation tests.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added `data_research_runtime_failed_only_repair_v1`, which runs normal research runtime and only attempts one simple alternate pandas repair when evidence remains failed/no-code/empty. Added failed-only metrics for attempts, selections, true fixes, regressions, override accuracy, and abstains. Added canary replay module and `scripts/write_data_canary_report.py` for comparing baseline and variant predictions on historical failure patterns.

#### Results
Focused tests passed: `36 passed`. Integration fake data ablation passed: `4 passed`. Full test suite passed: `189 passed`.

#### Error categories
Targets E05 tool-execution failure, E06 output-format failure, E09 verification failure, E11 eval failure, and E15 runtime/cost failure.

#### Decision
Freeze `data_research_runtime_portfolio_v2` as experimental until fresh tail50/dev100 validation. Use failed-only repair plus canary replay as the next low-risk accuracy ablation.

#### Next steps
Run canary replay when comparing a saved baseline/variant pair, then run tail50 with `data_research_runtime`, `data_research_runtime_failed_only_repair_v1`, and optionally `data_research_runtime_portfolio_v2`.

### 2026-06-17 — Tail50 failed-only repair and portfolio v2 analysis

#### Task
Analyze the fresh DataBench tail50 run comparing base research runtime, failed-only repair, and portfolio v2.

#### Capability targeted
Data analysis / accuracy attribution / ablation validity.

#### Context loaded
Read attached run metrics, recent project log/decisions, and saved predictions under `runs/databench_qwen35_tail50_failed_only_repair_v1`.

#### Agents used
Main analysis agent following the agent-harness-research-loop workflow.

#### Actions
Ran canary replay for failed-only versus base and portfolio v2 versus base. Compared task-level wins/regressions and inspected override/repair accounting fields.

#### Results
Base `data_research_runtime` scored 0.58. `data_research_runtime_failed_only_repair_v1` scored 0.60 but selected zero failed-only repairs, so its +1 task is not attributable to the failed-only module. `data_research_runtime_portfolio_v2` scored 0.64 with 3 portfolio overrides, 3 fixes, and 0 regressions. Canary replay: failed-only vs base `canary_pass_rate=0.333`, fixed 0, regressed 0; portfolio v2 vs base `canary_pass_rate=0.600`, fixed 3, regressed 0.

#### Error categories
E09 verification failure, E11 ablation attribution risk, E15 runtime/cost overhead.

#### Decision
Do not promote failed-only repair yet. Keep portfolio v2 experimental but continue validation because the fresh tail50 result shows actual override-caused fixes.

#### Next steps
Run dev100 or dev250 comparing `data_research_runtime` and `data_research_runtime_portfolio_v2`; include failed-only only if we want to keep monitoring it, not because it has proven a mechanism.

### 2026-06-17 — Data-analysis playbook engine v1

#### Task
Implement operational markdown playbooks for DataBench-style data-analysis tasks.

#### Capability targeted
Data analysis / task typing / tool-use reliability / self-verification / targeted repair.

#### Context loaded
Read project memory and protocol files, recent DataBench findings, current data runtime, metrics, reports, expert-card controls, compiler/portfolio modes, and fake data tests.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added a markdown playbook corpus and `playbook_engine.py` with target-free task classification, relevant/random/wrong-domain selection, compact playbook context, and obligation evaluation. Added modes `data_research_runtime_playbook_v1`, `data_research_runtime_random_playbook_v1`, and `data_research_runtime_wrong_domain_playbook_v1`. Integrated playbook obligations into primary prompts, verification prompts, repair prompts, predictions, metrics, reports, and run source hashing.

#### Results
Focused data tests passed: 43/43. Full test suite passed: 196/196. Target-leak grep showed no playbook engine use of target/scorer/oracle fields; existing target matches are post-hoc scoring/reporting or non-oracle policy names.

#### Error categories
Targets E04 tool-selection failure, E06 parsing/output-format failure, E08 computation failure, E09 verification failure, and E12 data-analysis failure.

#### Decision
Treat playbooks as procedural scaffold only, not evidence. Require relevant playbooks to beat random and wrong-domain controls on the same subset before claiming benefit.

#### Next steps
Run DataBench dev20 smoke with base, relevant playbook, random playbook, and wrong-domain playbook modes; only move to dev50 if format/runtime metrics do not regress.

### 2026-06-17 — DataBench dev20 playbook v1 failed control gate

#### Task
Analyze user-provided DataBench dev20 playbook ablation results.

#### Capability targeted
Data analysis / scaffold ablation validity / procedural playbook routing.

#### Context loaded
Read attached dev20 aggregate metrics and compared base runtime, relevant playbook, random playbook, and wrong-domain playbook modes.

#### Agents used
Main analysis agent following the agent-harness-research-loop workflow.

#### Actions
Compared accuracy, independent verification, repair rate, playbook selection, obligation pass rate, and latency across the four modes.

#### Results
Base `data_research_runtime` scored 0.90. Relevant `data_research_runtime_playbook_v1` scored 0.80. Random playbook control scored 0.85. Wrong-domain playbook control scored 0.80. Relevant playbooks increased latency and repair attempts while reducing independent verified accuracy.

#### Error categories
E09 verification failure risk, E11 eval gate failure, E15 cost/runtime failure, E16 memory/process risk if scaled despite failed controls.

#### Decision
Do not run playbook v1 on dev50/dev100 yet. Treat this as a negative gate result. The next change should reduce context and make playbooks diagnostic/obligation-only before allowing repair-triggering behavior.

#### Next steps
Implement a safer `data_research_runtime_playbook_guarded_v2` or revise v1 so playbooks do not trigger repair and only inject one high-confidence playbook under a stricter context budget; then rerun dev20 with the same controls.

### 2026-06-17 — Replay compare utility for faster scaffold iteration

#### Task
Reduce iteration time by adding offline comparison of saved data-analysis predictions.

#### Capability targeted
Evaluation / error analysis / ablation-driven scaffold improvement.

#### Context loaded
Inspected existing `predictions.jsonl` fields, canary replay tooling, DataBench playbook dev20 outputs, and data scoring utilities.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added `run_compare.py` and `scripts/compare_data_runs.py` to compare a baseline predictions file against one or more variant predictions files without model calls. Reports include accuracy deltas, fixed/regressed counts, task-level markdown/CSV/JSON, evidence-basis transitions, playbook frequencies, risk flags, repair rates, code success, verification rates, and latency deltas.

#### Results
Unit tests passed: 7/7 for compare and canary utilities. Replay over DataBench dev20 playbook run took effectively instant time and showed `playbook_v1` had 1 fix, 3 regressions, and +9.85s/problem latency versus base.

#### Error categories
E11 evaluation workflow bottleneck, E15 cost/runtime failure, E16 memory/process risk from slow iteration loops.

#### Decision
Use replay comparison before any new dev50/dev100 scoring when the change can be evaluated from saved predictions, selector outputs, or report fields.

#### Next steps
Use replay reports to design playbook v2 against the exact three dev20 regressions before spending another live Qwen run.

### 2026-06-17 — PRD research task for no-finetuning agent improvements

#### Task
Execute `prd.json` US-001 through US-006 as a research task and converge on one implementation plan.

#### Capability targeted
Data analysis / tool-use reliability / self-verification / scaffold search / benchmark-driven agent improvement.

#### Context loaded
Read `prd.json`, project memory and protocol files, recent DataBench findings, current ablation plan, error taxonomy, contamination policy, and recent research log entries. Reviewed relevant agent-reasoning and tool-use literature: ReAct, Reflexion, Self-Refine, Tree of Thoughts, self-consistency, PAL, Program of Thoughts, LEVER, Data Interpreter, ReAcTable, DATER, Agentless, self-debugging with generated tests, multi-agent verification, and test-time compute scaling for agents.

#### Agents used
Simulated the requested reviewer roles from `prd.json`: production agent systems engineer, ML evaluation/benchmarking engineer, and reasoning systems researcher.

#### Actions
Created `reports/agent_technique_roadmap.md` with a technique inventory, independent reviewer proposals, debate, consensus roadmap, and one concrete implementation plan.

#### Results
Selected `data_research_runtime_consensus_v1` as the highest-ROI next implementation: an uncertainty-triggered best-of-N executed-code mode. It should only run extra candidate generation on weak or semantically suspicious evidence, execute candidates, cluster scalar answers, and override baseline only under conservative agreement rules.

#### Error categories
Targets E04 tool-selection failure, E05 tool-execution failure, E07 reasoning failure, E08 computation failure, E09 verification failure, E11 eval workflow risk, E12 data-analysis failure, and E15 cost/runtime failure.

#### Decision
Do not pursue broader playbook/context expansion or more heuristic portfolio stacking as the next step. The next implementation should be a narrow consensus mode with replay-first validation, explicit true-fix/regression accounting, and dev20 gate before dev50/dev100.

#### Next steps
Implement `data_research_runtime_consensus_v1` with focused unit tests and replay checks, then run a small dev20 ablation against `data_research_runtime` and `data_research_runtime_portfolio_v2`.

### 2026-06-17 — Implemented DataBench consensus runtime v1

#### Task
Implement the selected PRD roadmap plan: `data_research_runtime_consensus_v1`.

#### Capability targeted
Data analysis / test-time compute / tool-use reliability / self-verification / evidence-based selection.

#### Context loaded
Read project memory and protocol files, recent findings, decisions, ablation plan, error taxonomy, contamination policy, and current data-analysis runtime/metrics/reports/tests.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added `data_research_runtime_consensus_v1`, an uncertainty-triggered best-of-N executed-code mode. It runs the normal research runtime, builds a semantic risk report, skips clean multi-support cases, generates two compact alternate pandas candidates only on weak or suspicious evidence, executes both, groups type-valid scalar answers by semantic equivalence, and overrides runtime only under conservative agreement rules. Added prediction fields, aggregate metrics, report sections, unit tests, and fake ablation coverage.

#### Results
Focused test suite passed: `tests/unit/test_data_analysis_runtime.py`, `tests/unit/test_data_metrics.py`, and `tests/integration/test_data_analysis_ablation_fake.py` returned 41/41 passing. Target-leak grep showed the new consensus path does not introduce target/scorer access in runtime; target matches remain post-hoc scoring/reporting or existing graph state policy references.

#### Error categories
Targets E04 tool-selection failure, E05 tool-execution failure, E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, and E15 cost/runtime failure.

#### Decision
Treat consensus v1 as experimental until dev20 and fresh validation show true fixes exceeding regressions. Do not claim accuracy gain until `consensus_true_fix_count > consensus_regression_count` on a fresh slice.

#### Next steps
Run DataBench dev20 comparing `data_research_runtime`, `data_research_runtime_portfolio_v2`, and `data_research_runtime_consensus_v1`; only proceed to dev50/tail50 if consensus has no format/runtime regression and override accounting is positive.

### 2026-06-17 — Paper-guided micro-ideas for improving portfolio v2

#### Task
Brainstorm paper-inspired micro-improvements on top of `data_research_runtime_portfolio_v2` after user-provided dev20 showed base `0.80`, portfolio v2 `1.00`, and consensus v1 `0.80`.

#### Capability targeted
Data analysis / answer arbitration / execution-guided verification / low-latency scaffold improvement.

#### Context loaded
Read project memory/protocol files and recent DataBench findings. Reviewed relevant literature and mechanisms: ReAcTable, DATER, LEVER, execution-guided decoding, self-consistency, Binder, Data Interpreter, and self-debugging with generated tests.

#### Agents used
Spawned `data_analysis_researcher`, `eval_engineer`, and `verifier` subagents.

#### Actions
Synthesized subagent proposals into a micro-ablation shortlist focused on single-variable improvements to compiler confidence, semantic-risk gating, boolean/polarity checks, and portfolio override attribution. Verifier explicitly warned against broad heuristic stacking, prompt/context additions, and scaling consensus v1 after the dev20 no-op.

#### Results
Best immediate candidates are: compiler conflict margin, semantic flag whitelist, alternate-code self-risk check with real artifacts, boolean wrong-type forced compiler lane, negation polarity checker, schema-link confidence penalty, and risk-sliced reporting. Evaluation should use portfolio v2 as the fixed baseline, replay/canary first, then dev20/dev50/tail50 gates.

#### Error categories
Targets E04 tool-selection failure, E05 tool-execution failure, E08 computation failure, E09 verification failure, E11 eval workflow risk, E12 data-analysis failure, E13 overfitting, and E15 cost/runtime failure.

#### Decision
Do not implement broad `portfolio_v3` or more playbook/context prompting. The next implementation should be one narrow micro-ablation, preferably compiler conflict-margin or semantic flag whitelist, with `data_research_runtime_portfolio_v2` as the baseline.

#### Next steps
Add an A012 portfolio-v2 micro-improvement ladder to `ABLATION_PLAN.md` if proceeding, then implement the lowest-risk replay-friendly change first.

### 2026-06-17 — Implemented portfolio v2 micro-ablation modes

#### Task
Implement isolated `data_research_runtime_portfolio_v2_e1` through `data_research_runtime_portfolio_v2_e6` for DataBench micro-ablation scoring.

#### Capability targeted
Data analysis / portfolio arbitration / execution-guided verification / semantic-risk calibration / controlled scaffold ablations.

#### Context loaded
Read project memory/protocol files, recent DataBench findings, the current ablation plan, and the data-analysis runtime/compiler/semantic-check/metrics/reporting code.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow; design follows the prior subagent brainstorm and verifier warning to avoid broad `portfolio_v3` stacking.

#### Actions
Added a `PortfolioVariantConfig` switchboard and six isolated modes: `e1` alternate self-risk check, `e2` compiler conflict-margin abstention, `e3` boolean-forced compiler selection, `e4` polarity-sensitive diagnostic trigger, `e5` mean-denominator guard, and `e6` SQL verifier for compiler-expressible override candidates. Added prediction fields, aggregate metrics, report sections, unit tests, and fake ablation coverage. Kept `data_research_runtime_portfolio_v2` unchanged as the comparison baseline.

#### Results
Focused test suite passed: 64/64. Full test suite passed: 212/212. Target-leak grep showed target/scorer matches only in post-hoc scoring/reporting/comparison/canary paths and existing graph oracle-scrub policy references.

#### Error categories
Targets E04 tool-selection failure, E05 tool-execution failure, E08 computation failure, E09 verification failure, E11 eval workflow risk, E12 data-analysis failure, E13 overfitting, and E15 cost/runtime failure.

#### Decision
Treat all `eN` modes as controlled micro-ablations. Do not combine them into `portfolio_v3` until isolated dev20/dev50/tail50 results show which single mechanism actually helps over frozen `portfolio_v2`.

#### Next steps
Run DataBench dev20 comparing `data_research_runtime`, `data_research_runtime_portfolio_v2`, and all `data_research_runtime_portfolio_v2_eN` modes. Promote only variants that tie or beat `portfolio_v2` without increasing true regressions.

### 2026-06-18 — Implemented risk-triggered executable beam repair

#### Task
Add a principled beam-search style accuracy module for DataBench without broad `portfolio_v3` heuristic stacking.

#### Capability targeted
Data analysis / test-time compute / executable candidate search / answer arbitration / tool-use reliability.

#### Context loaded
Loaded AGENTS.md workflow, project memory/protocol files, recent DataBench results, current ablation plan, error taxonomy, and the data-analysis runtime/metrics/reports/tests.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow. The design reflects prior subagent feedback: keep portfolio v2 frozen, add one controlled mechanism, require target-free selection and post-hoc fix/regression accounting.

#### Actions
Added `data_research_runtime_beam_repair_v1`. The mode runs normal research runtime and compiler diagnostics, excludes compiler artifacts from the solver prompt, builds semantic-risk signals, and only triggers one extra LLM call for multiple pandas candidates when runtime evidence is weak, critical, or suspicious. Beam candidates are executed, normalized, pruned for answer-type/scalar/semantic-risk issues, grouped by answer equivalence, and selected only under conservative agreement rules. Added prediction fields, aggregate metrics, report sections, unit tests, and fake ablation coverage.

#### Results
Focused test suite passed: `tests/unit/test_data_analysis_runtime.py`, `tests/unit/test_data_metrics.py`, and `tests/integration/test_data_analysis_ablation_fake.py` returned 51/51 passing. Full test suite passed: 217/217. Target-leak grep showed new `score_data_prediction` references only in `metrics.py` post-hoc accounting; runtime target fields remain returned state/prediction fields after solving.

#### Error categories
Targets E04 tool-selection failure, E05 tool-execution failure, E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, E13 overfitting, and E15 cost/runtime failure.

#### Decision
Treat `data_research_runtime_beam_repair_v1` as experimental. It is not a public improvement claim until it beats `data_research_runtime_portfolio_v2` on fresh validation with `beam_true_fix_count > beam_regression_count`.

#### Next steps
Run a small DataBench dev20 comparison: `data_research_runtime`, `data_research_runtime_portfolio_v2`, and `data_research_runtime_beam_repair_v1`. Promote to dev50/tail50 only if beam has no format/runtime regression and override accounting is positive.

### 2026-06-18 — Diagnosed dev20 beam result and added portfolio-plus-beam mode

#### Task
Analyze the user-run DataBench dev20 result for `data_research_runtime_beam_repair_v1` and patch the next testable variant.

#### Capability targeted
Data analysis / answer arbitration / executable beam search / evaluation validity.

#### Context loaded
Loaded the user-provided dev20 metrics, the run directory `runs/databench_qwen35_dev20_beam_repair_v1`, task-level predictions, reports for failed/changed tasks, A013, and current runtime/tests.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Compared task-level outputs for base runtime, `portfolio_v2`, and plain beam. Found that plain beam stayed at base accuracy because it was not layered on top of portfolio and because Qwen emitted malformed almost-JSON, causing `no_valid_beam_candidates` in portfolio-fix cases. Added robust beam `python_code` recovery for malformed JSON and added `data_research_runtime_portfolio_v2_beam_v1`, which runs portfolio v2 first and only uses beam if portfolio did not already select supported evidence. Added tests and fake ablation coverage.

#### Results
User-run dev20 before patch: base runtime 0.80, `portfolio_v2` 1.00, plain beam 0.80. Post-patch focused tests passed 53/53. Full test suite passed 219/219. Target-leak grep still shows target/scorer usage only in post-hoc metrics/reports/state/comparison paths.

#### Error categories
E05 tool-execution/format failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Do not scale plain `data_research_runtime_beam_repair_v1`; treat it as diagnostic. The valid next comparison is `data_research_runtime_portfolio_v2` versus `data_research_runtime_portfolio_v2_beam_v1`.

#### Next steps
Run a small dev20 or fresh tail20 comparison with `data_research_runtime_portfolio_v2` and `data_research_runtime_portfolio_v2_beam_v1`; promote only if portfolio-plus-beam ties or beats portfolio with positive beam fix/regression accounting.

### 2026-06-18 — Analyzed fresh portfolio-plus-beam slice

#### Task
Analyze the user-provided DataBench portfolio-plus-beam run and decide whether to scale beam search.

#### Capability targeted
Data analysis / executable candidate search / answer arbitration / evaluation validity.

#### Context loaded
Read the attached terminal output, project memory, findings, ablation plan, evaluation protocol, error taxonomy, contamination policy, and run artifacts under `runs/databench_qwen35_tail20_portfolio_beam_v1`.

#### Agents used
Main agent following the agent-harness-research-loop workflow.

#### Actions
Compared aggregate metrics and task-level predictions for `data_research_runtime_portfolio_v2` and `data_research_runtime_portfolio_v2_beam_v1`. Inspected changed answers, beam selected cases, failed beam attempts, and beam candidate execution errors.

#### Results
The run contained 30 examples. `portfolio_v2` scored 15/30, while `portfolio_v2_beam_v1` scored 16/30. Beam produced one true fix and zero regressions: `databench_059_006_London`, where portfolio answered `Greater London, England, United Kingdom` and beam selected `Westminster` from two agreeing candidates. Beam attempted on 18/30 tasks, selected on 5/30, overrode on 1/30, and had low candidate execution success (`0.37`). Many failed FIFA attempts used nonexistent or poorly grounded column names.

#### Error categories
E05 tool-execution failure, E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Treat portfolio-plus-beam as promising but not promoted. Do not increase beam width or launch larger expensive runs until candidate generation is made schema-grounded enough to improve valid candidate rate.

#### Next steps
Implement or design a schema-grounded beam candidate generator that constrains column/value references to observed schema summaries, then rerun a cheap 20-30 example slice against frozen `portfolio_v2`.

### 2026-06-18 — Added schema-grounded beam candidate guard

#### Task
Implement the next beam improvement identified from the fresh portfolio-plus-beam slice: reduce invalid beam candidates caused by invented or incorrectly cased column names.

#### Capability targeted
Data analysis / executable candidate search / schema grounding / tool-use reliability.

#### Context loaded
Read project memory, findings, decisions, harness design, benchmark registry, evaluation protocol, error taxonomy, contamination policy, A013, and the current beam runtime/tests.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added a compact schema grounding contract to the beam candidate prompt with exact column names, dtypes, numeric ranges, and categorical examples. Added a target-free pre-execution guard that parses generated beam code and prunes candidates referencing unknown dataframe columns via direct `df[...]` access or common pandas column methods such as `groupby`, `sort_values`, `nlargest`, and `dropna(subset=...)`. Added unit coverage for the contract, schema guard, and end-to-end pruning behavior.

#### Results
Focused data tests passed: 55/55. Full test suite passed: 221/221. Target-leak grep showed no new runtime target/scorer access; target references remain in post-hoc metrics/reports/comparison/canary paths or existing graph state policy code.

#### Error categories
E05 tool-execution failure, E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Keep the same `data_research_runtime_portfolio_v2_beam_v1` mode rather than creating a new mode; this is a quality fix to candidate construction/validation, not a new scaffold variable. Compare against frozen `portfolio_v2` on a cheap 20-30 example slice before any larger run.

#### Next steps
Rerun the 30-example portfolio-vs-portfolio-beam slice and inspect `beam_execution_success_rate`, `avg_beam_valid_candidate_count`, `beam_true_fix_count`, and `beam_regression_count`.

### 2026-06-18 — Analyzed schema-guard beam run and added alias canonicalization

#### Task
Analyze the user-provided schema-guard portfolio-plus-beam run and patch the next schema-grounding bottleneck.

#### Capability targeted
Data analysis / executable candidate search / schema grounding / DataBench header canonicalization.

#### Context loaded
Read the attached terminal output, run artifacts under `runs/databench_qwen35_tail30_portfolio_beam_schema_guard`, recent findings, and A013.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Compared aggregate metrics and task-level diffs for `portfolio_v2` versus `portfolio_v2_beam_v1`. Identified two beam true fixes and zero regressions. Inspected pruned beam candidates and found many candidates used human-readable aliases such as `Overall`, `Potential`, `Nationality`, or `Preferred Foot`, while the actual DataBench CSV headers are exact strings such as `Overall<gx:number>` and `Nationality<gx:category>`. Added target-free alias canonicalization that rewrites unique aliases to exact CSV headers before beam execution.

#### Results
Schema-guard run: `portfolio_v2` scored 15/30, `portfolio_v2_beam_v1` scored 17/30, `beam_true_fix_count=2`, `beam_regression_count=0`. Fixed tasks: `databench_066_007_Fifa` and `databench_069_007_Fifa`. Focused tests after alias canonicalization passed: 56/56. Full suite was interrupted by the user before completion and is not counted.

#### Error categories
E05 tool-execution failure, E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Keep `portfolio_v2_beam_v1` experimental but more promising. Do not scale to a large run until alias canonicalization is evaluated on the same 30-example slice or a fresh tail50 slice.

#### Next steps
Rerun `data_research_runtime_portfolio_v2` versus `data_research_runtime_portfolio_v2_beam_v1` after alias canonicalization, then inspect whether schema-grounding errors drop and beam valid candidate rate increases.

### 2026-06-18 — Replayed beam alias canonicalization offline

#### Task
Validate the alias canonicalization patch without launching another model evaluation.

#### Capability targeted
Data analysis / executable candidate search / schema grounding / eval-cost control.

#### Context loaded
Loaded project memory/protocol files, Finding 005, A013, and saved predictions from `runs/databench_qwen35_tail30_portfolio_beam_schema_guard/data_research_runtime_portfolio_v2_beam_v1/predictions.jsonl`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added `scripts/replay_beam_schema_alias.py`, an offline replay tool that rebuilds CSV schema artifacts, canonicalizes saved schema-pruned beam candidate code, executes the rewritten code locally, simulates the current beam selector, and writes JSON/Markdown reports. The tool does not call the model and uses target answers only for post-hoc accounting.

#### Results
Replay report written to `reports/databench_tail30_beam_alias_replay.md` and `.json`. On 30 saved examples, the old beam run had 21 schema-error candidates. Alias canonicalization rewrote all 21, made 13 executable and 12 valid, and simulated a change from 17/30 to 22/30 accuracy with five true fixes and zero regressions versus the saved final answers. One wrong-to-wrong change remained on `databench_062_007_Fifa`.

#### Error categories
E05 tool-execution failure, E08 computation failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Use offline replay as the first gate for beam/runtime code patches. The replay result justifies a live validation run, but is not itself a benchmark claim.

#### Next steps
If running live validation, use a small fresh slice or the same tail30 only to validate that alias canonicalization increases `beam_execution_success_rate`, `beam_valid_candidate_count`, and true fixes without regressions. Before larger runs, add aggregate metrics for schema rewrite and schema-prune counts.

### 2026-06-18 — Extended beam alias canonicalization to derived dataframe expressions

#### Task
Improve the beam schema alias canonicalizer using the remaining failures from offline replay, without launching another model evaluation.

#### Capability targeted
Data analysis / executable candidate search / schema grounding / eval-cost control.

#### Context loaded
Loaded project skill instructions, recent research log, Finding 005, A013, current runtime code, current tests, and the replay report under `reports/databench_tail30_beam_alias_replay.md`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Extended target-free alias canonicalization to infer dataframe-like derived variables such as `calc_df`, `france_data`, `subset`, and `result_df`, and to rewrite aliases inside chained pandas expressions such as `df[...]['Nationality']`, `groupby('Preferred Foot')`, and `result_df.loc[..., 'Preferred Foot']`. Kept the schema guard conservative and used the broader variable inference only for alias rewriting. Added unit coverage for derived dataframe and chained pandas alias rewriting.

#### Results
Focused runtime tests passed: 48/48. Focused data suite passed: 57/57. Offline replay on the saved schema-guard predictions improved from 13 to 19 newly executable rewritten candidates and from 12 to 16 newly valid candidates, with still-failed candidates dropping from 8 to 2. Simulated final answer accounting remained 17/30 to 22/30 with five true fixes and zero regressions versus saved final answers. Added live aggregate counters for beam schema grounding and rewrite activity so future runs expose canonicalizer effect directly in metrics.

#### Error categories
E05 tool-execution failure, E08 computation failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Keep improving beam execution through target-free static code/schema canonicalization only when offline replay demonstrates a concrete reduction in failed candidates. The remaining two replay failures are pandas-logic failures, not schema alias failures.

#### Next steps
Add aggregate beam schema metrics (`beam_schema_grounding_error_count`, `beam_schema_rewrite_count`, and rewrite execution/valid counts) so future live runs expose whether the canonicalizer is active and useful without manual JSON inspection.

### 2026-06-18 — Added reusable cache for frozen data modes

#### Task
Avoid rerunning unchanged DataBench baseline/frozen modes after interrupted or repeated ablations.

#### Capability targeted
Evaluation workflow / cost-runtime control / reproducibility.

#### Context loaded
Loaded the current data runtime cache implementation and fake data-analysis integration tests.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Generalized the existing baseline cache into a data-mode cache. The default cached modes are `data_strong_prompt`, `data_python_tool`, `data_research_runtime`, and `data_research_runtime_portfolio_v2`. Cache keys include mode, model settings, task IDs, dataset/data-file fingerprints, random seed, and tool limits. Cache can be configured through `data_cache_modes`, `data_extra_cache_modes`, `data_no_cache_modes`, `data_mode_cache_dir`, and disabled with `disable_data_mode_cache`. Kept `baseline_cache.json` for backward compatibility and added `data_mode_cache.json`.

#### Results
Focused cache tests passed, including cache reuse for `data_research_runtime` and `data_research_runtime_portfolio_v2` without model calls. Focused data suite passed: 58/58.

#### Error categories
E11 evaluation workflow risk, E15 cost/runtime failure.

#### Decision
Use cached frozen modes as the default when comparing experimental modes such as `portfolio_v2_beam_v1`. Disable cache in tests or experiments that intentionally validate fresh execution behavior.

#### Next steps
Use a fresh output directory for live comparisons; cached frozen modes will materialize predictions/metrics/reports before experimental modes run.

### 2026-06-18 — Validated portfolio-plus-beam canonicalization on tail30

#### Task
Analyze the user-provided live DataBench tail30 run after beam schema alias canonicalization.

#### Capability targeted
Data analysis / executable beam search / schema grounding / answer arbitration.

#### Context loaded
Read the attached terminal output, metrics and predictions under `runs/databench_qwen35_tail30_portfolio_beam_canon_v2`, and compared task-level outputs with `scripts/compare_data_runs.py`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Compared frozen `data_research_runtime_portfolio_v2` against `data_research_runtime_portfolio_v2_beam_v1`, inspected changed task answers, and wrote comparison reports to `reports/databench_tail30_beam_canon_v2_compare`.

#### Results
`portfolio_v2` scored 15/30. `portfolio_v2_beam_v1` scored 22/30, delta +7 tasks. Beam accounting reported `beam_override_count=8`, `beam_true_fix_count=7`, `beam_regression_count=0`, `beam_override_accuracy=0.875`, `beam_execution_success_rate=0.754`, and `avg_beam_valid_candidate_count=1.067`. Schema alias canonicalization was active with `beam_schema_rewrite_count=34`, `beam_schema_rewrite_candidate_count=21`, `beam_schema_rewrite_execution_success_count=19`, and `beam_schema_rewrite_valid_count=16`. True fixes: `databench_061_007_Fifa`, `063`, `064`, `066`, `068`, `069`, and `070`. `databench_062_007_Fifa` changed from wrong/empty to wrong `False`, so it is a wrong-to-wrong selection, not a regression.

#### Error categories
E05 tool-execution failure, E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Treat `data_research_runtime_portfolio_v2_beam_v1` as a serious validation candidate. Do not keep tuning tail30; the next meaningful gate is fresh tail50/dev100 with frozen `portfolio_v2` as baseline.

#### Next steps
Run a fresh larger validation only after ensuring cache materialization is active for frozen modes. If cache does not hit, inspect `data_mode_cache.json`/`run_manifest.json` before spending another long run.

### 2026-06-18 — Implemented fragile clean-multisupport beam v2

#### Task
Implement one isolated improvement over `data_research_runtime_portfolio_v2_beam_v1` for DataBench: allow beam search to challenge suspiciously clean multi-support answers only on fragile task shapes.

#### Capability targeted
Data analysis / executable beam search / false-confidence detection / answer arbitration.

#### Context loaded
Read the agent-harness-research-loop skill, current runtime beam code, current beam tests, fake data-analysis integration test, A013, Finding 005, and recent research log entries.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added `data_research_runtime_portfolio_v2_beam_v2` as a separate mode. Added target-free fragile clean-multisupport triggering for unique count, missingness, mean, rank/common, extreme value, and threshold questions. Added a required-operation guard so clean multi-support overrides need two agreeing low-risk beam candidates that use the expected pandas operation. Kept negated boolean clean-multisupport cases diagnostic-only. Added prediction fields for required-operation reason/pass count and fragile clean-multisupport activity. Added unit and fake ablation integration coverage.

#### Results
Focused tests passed: `tests/unit/test_data_analysis_runtime.py`, `tests/unit/test_data_metrics.py`, and `tests/integration/test_data_analysis_ablation_fake.py` passed 62/62. Target-leak grep showed no new runtime selector access to target/scorer fields; matches remain in post-hoc scoring/reporting/state/comparison paths.

#### Error categories
E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Treat `portfolio_v2_beam_v2` as an unvalidated ablation candidate. It should be compared directly against frozen `portfolio_v2` and `portfolio_v2_beam_v1`; do not merge this behavior into `beam_v1`.

#### Next steps
Run a fresh tail50 comparison of `data_research_runtime_portfolio_v2`, `data_research_runtime_portfolio_v2_beam_v1`, and `data_research_runtime_portfolio_v2_beam_v2`, then inspect true fixes/regressions and whether fragile clean-multisupport triggers actually fire.

### 2026-06-18 — Implemented grounding probe and step-tools modes

#### Task
Add a deterministic grounding/decomposition/validation layer for DataBench tasks and wire it into standalone and beam-combined runtime modes.

#### Capability targeted
Data analysis / schema grounding / step decomposition / intermediate validation / executable beam repair.

#### Context loaded
Read the agent-harness-research-loop skill, current DataBench runtime modes, `portfolio_v2_beam_v2` implementation, metrics, reports, fake model behavior, and existing fake ablation tests.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added `grounding_probe.py`, `step_planner.py`, and `step_validator.py`. Added modes `data_research_runtime_step_tools_v1` and `data_research_runtime_portfolio_v2_beam_v2_step_tools_v1`. The new modes build target-free schema/value/operation probe artifacts, inject a compact step plan and `STEP_OUTPUTS_JSON` contract into primary/verification/beam prompts, validate intermediate outputs, and convert failed step validation into semantic-risk flags for beam triggering. Added metrics/report fields for grounding probe rate, step plan rate, step output presence, step validation pass/critical rates, required-operation pass rate, and zero-row warnings.

#### Results
Focused tests passed: 73/73. Full suite passed: 239/239 with six existing `ast.Str` deprecation warnings. Target-leak grep showed no new target/scorer usage in the new probe/planner/validator paths; matches remain in post-hoc scoring/reporting/state/comparison code and existing graph state/repair-policy code.

#### Error categories
E04 tool-selection failure, E05 tool-execution failure, E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure.

#### Decision
Treat step-tools as an unvalidated ablation layer. The standalone mode tests whether deterministic grounding and validation help normal runtime; the combined mode tests whether step validation gives `portfolio_v2_beam_v2` better beam triggers and candidate pruning. Do not merge this into frozen `portfolio_v2_beam_v2` until fresh dev20/tail50 results justify it.

#### Next steps
Run dev20 smoke comparing `data_research_runtime_portfolio_v2`, `data_research_runtime_portfolio_v2_beam_v2`, `data_research_runtime_step_tools_v1`, and `data_research_runtime_portfolio_v2_beam_v2_step_tools_v1`, then inspect step-validation failure counts before any tail50 run.

### 2026-06-18 — Analyzed DataBench dev30 step-tools run

#### Task
Analyze the user-provided DataBench dev30 run for the new step-tools modes.

#### Capability targeted
Data analysis / step validation / beam triggering / answer arbitration.

#### Context loaded
Read the attached terminal output and local predictions under `runs/databench_qwen35_dev30_step_tools_v1`. Compared task-level outputs with `scripts/compare_data_runs.py`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Compared `data_research_runtime_portfolio_v2_beam_v2_step_tools_v1` against `data_research_runtime_portfolio_v2` and `data_research_runtime_portfolio_v2_beam_v2`. Wrote comparison reports to `reports/dev30_step_tools_vs_portfolio_v2` and `reports/dev30_step_tools_vs_beam_v2`.

#### Results
On dev30, `portfolio_v2` scored 25/30, `portfolio_v2_beam_v2` scored 25/30, `data_research_runtime_step_tools_v1` scored 18/30, and `portfolio_v2_beam_v2_step_tools_v1` scored 26/30. The combined step-tools mode fixed three tasks versus beam v2 (`databench_019_002_Titanic`, `databench_020_002_Titanic`, `databench_022_003_Love`) and regressed two tasks (`databench_004_001_Forbes`, `databench_010_001_Forbes`), net +1/30. Standalone step-tools underperformed badly, with `step_validation_pass_rate=0.30`, `step_validation_critical_rate=0.70`, and accuracy 18/30. Combined step-tools improved portfolio override accounting on this dev slice (`portfolio_true_fix_count=9`, `portfolio_regression_count=0`) but had high latency (`77.6s/problem`) and frequent critical step-validation flags (`22/30`).

#### Error categories
E06 parsing/output-format failure, E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Do not promote standalone `data_research_runtime_step_tools_v1`. Treat combined `portfolio_v2_beam_v2_step_tools_v1` as a cautious validation candidate only if we first reduce over-triggering: step validation is useful as a risk signal, but too noisy as a strict correctness gate. The next change should make step validation softer or trigger-only rather than heavily shaping primary generation.

#### Next steps
Before tail50, consider a lower-risk variant that keeps grounding/step validation out of the primary prompt and uses it only after execution to trigger repair/beam. If running evaluation now, compare only `portfolio_v2_beam_v2` versus `portfolio_v2_beam_v2_step_tools_v1` on tail50 and watch regressions/latency.

### 2026-06-19 — Rejected step-tools v1 after DataBench dev250

#### Task
Analyze the overnight DataBench dev250 run comparing `portfolio_v2_beam_v2` and `portfolio_v2_beam_v2_step_tools_v1`.

#### Capability targeted
Data analysis / step validation / beam triggering / evaluation discipline.

#### Context loaded
Read the attached terminal output and local predictions under `runs/databench_qwen35_dev250_step_tools_v1_fresh`. Generated a task-level comparison with `scripts/compare_data_runs.py`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Compared baseline and variant predictions and wrote comparison report to `reports/dev250_step_tools_vs_beam_v2`. Inspected fixes, regressions, failure counts, evidence bases, semantic-risk flags, and step-validation counters.

#### Results
`data_research_runtime_portfolio_v2_beam_v2` scored 205/250 (0.82). `data_research_runtime_portfolio_v2_beam_v2_step_tools_v1` scored 180/250 (0.72), delta -25 tasks. Task-level diff: 12 fixes, 37 regressions. Variant latency increased from 51.7s/problem to 79.2s/problem. Step validation was noisy: `step_outputs_present_rate=0.704`, `step_validation_pass_rate=0.368`, `step_validation_critical_rate=0.632`, with failure counts `scalarize_answer=76`, `ground_columns=65`, `ground_values=33`, `filter_rows=8`, `aggregate_or_rank=5`. The variant often converted executable/correct baseline paths into `llm_or_failed_code` or wrong independent overrides.

#### Error categories
E06 parsing/output-format failure, E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Reject `data_research_runtime_portfolio_v2_beam_v2_step_tools_v1` as an accuracy mode. Do not run it on larger subsets. Keep the new probe/planner/validator modules only as diagnostics and as raw material for a future post-hoc audit variant that does not burden the primary solver prompt.

#### Next steps
Implement a safer `step_audit_v1` design only if continuing in this direction: no primary prompt injection, no `STEP_OUTPUTS_JSON` requirement for the main solver, use deterministic code/schema audit post-hoc to trigger beam/repair, and pass grounding context only to beam candidates.

### 2026-06-19 — Added selector replay, date normalization, and guarded beam v3

#### Task
Check regressions from saved DataBench predictions, fix answer-format issues, and make answer selection more conservative where replay shows avoidable regressions.

#### Capability targeted
Data analysis / answer normalization / beam selection / evaluation replay.

#### Context loaded
Read project memory files, current scorer, data runtime beam/portfolio selectors, fake ablation tests, and saved dev250 predictions from `runs/databench_qwen35_dev250_step_tools_v1_fresh/data_research_runtime_portfolio_v2_beam_v2/predictions.jsonl`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added ISO-midnight datetime canonicalization to data scoring, invalidated data-mode cache version, added `data_research_runtime_portfolio_v2_beam_v3`, and added `scripts/replay_data_selector_policies.py` for target-free offline selector replay over saved predictions. Beam v3 keeps the v2 diagnostic beam trigger on fragile clean multi-support tasks but forbids overriding clean `primary_and_independent_verification_agree`/`multi_support` answers when beam disagrees.

#### Results
Focused tests passed: 59/59. Selector replay on saved dev250 showed:
- current scoring after date normalization: 207/250, up from the previous 205/250 due to date/datetime format equivalence;
- disabling `beam_fragile_clean_multisupport_agree` overrides: 209/250, four changed rows, two fixes, zero regressions;
- disabling single simple critical overrides: 208/250, five changed rows, three fixes, two regressions;
- combining both guards: 210/250, nine changed rows, five fixes, two regressions.

#### Error categories
E06 parsing/output-format failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure.

#### Decision
Promote date canonicalization as a scorer normalization fix. Keep `beam_v2` frozen for historical comparison and evaluate `beam_v3` as the safer selection policy. Do not implement the broad simple-alternate critical guard yet because replay showed real regressions.

#### Next steps
Run a fresh dev50/tail50 comparison of `data_research_runtime_portfolio_v2_beam_v1`, `data_research_runtime_portfolio_v2_beam_v2`, and `data_research_runtime_portfolio_v2_beam_v3` before any larger run.

### 2026-06-20 — Analyzed dev250 beam v3 run and added compiler-veto beam v4

#### Task
Analyze the overnight DataBench dev250 run comparing `portfolio_v2_beam_v1`, `portfolio_v2_beam_v2`, and `portfolio_v2_beam_v3`, then implement the smallest target-free selector guard suggested by task-level replay.

#### Capability targeted
Data analysis / beam selection / portfolio arbitration / regression prevention.

#### Context loaded
Read the attached terminal output, current project memory, beam/portfolio runtime selector code, and saved predictions under `runs/databench_qwen35_dev250_beam_v3_guarded_20260619_214028`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Compared the overnight run with `scripts/compare_data_runs.py`. Added `data_research_runtime_portfolio_v2_beam_v4` as an isolated variant over v3. Beam v4 keeps v3's clean-multisupport diagnostic policy and adds one guard: when a simple alternate wants to override but the compiler has a type-valid answer that agrees with the current runtime answer and disagrees with the simple alternate, keep the runtime answer.

#### Results
Live dev250 results: `portfolio_v2_beam_v1` scored 209/250 (0.836), `portfolio_v2_beam_v2` scored 207/250 (0.828), and `portfolio_v2_beam_v3` scored 208/250 (0.832). V2 regressed two tasks versus v1 through `beam_fragile_clean_multisupport_agree`; v3 removed those but still regressed versus v1 on a simple-alternate override. Offline replay over saved v3 predictions found that the v4 compiler-veto guard would change two `portfolio_simple_semantic_repair` answers, fixing both and causing zero regressions, moving saved v3 from 208/250 to 210/250. Focused tests passed: 65/65. Target-leak grep showed only existing post-hoc scoring/reporting and graph-state references.

#### Error categories
E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure.

#### Decision
Keep `portfolio_v2_beam_v1` as the current live winner. Treat `portfolio_v2_beam_v4` as a replay-positive validation candidate, not a claimed improvement, until a fresh live run compares it against v1.

#### Next steps
Run a fresh overnight comparison of `data_research_runtime_portfolio_v2_beam_v1`, `data_research_runtime_portfolio_v2_beam_v3`, and `data_research_runtime_portfolio_v2_beam_v4` on a 250-example DataBench subset. Promote v4 only if it beats v1 or ties with fewer selector regressions.

### 2026-06-21 — Evaluated beam v4 on DataBench dev500

#### Task
Analyze the user-provided DataBench dev500 run comparing current champion `portfolio_v2_beam_v1` against replay-positive candidate `portfolio_v2_beam_v4`.

#### Capability targeted
Data analysis / beam selection / portfolio arbitration / validation discipline.

#### Context loaded
Read the attached terminal output and local run artifacts under `runs/databench_qwen35_dev500_beam_v1_vs_v4_20260620_100642`. Generated a task-level comparison report with `scripts/compare_data_runs.py`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Compared `data_research_runtime_portfolio_v2_beam_v4` against `data_research_runtime_portfolio_v2_beam_v1` and wrote comparison artifacts to `reports/dev500_beam_v1_vs_v4_20260620`. Inspected the two task-level differences.

#### Results
Both modes scored 406/500 accuracy (0.812). V4 was slower by +5.35 seconds/problem. Task-level diff was neutral: one v4 fix and one v4 regression. V4 fixed `databench_047_005_NYC` ("How many complaints were raised at midnight?") by vetoing a bad simple-alternate answer and allowing beam candidates to select 14811. V4 regressed `databench_486_049_Boris` ("What is the highest number of retweets...") because the run did not trigger simple alternate repair and kept an executed primary answer of 0, while v1's simple failed-runtime repair selected 117386. V4 guard activity was small (`compiler_veto_simple_alternate=3`) and did not translate into net accuracy gain.

#### Error categories
E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
Do not promote `portfolio_v2_beam_v4`. Keep `portfolio_v2_beam_v1` as the current champion for public/results positioning. Treat v4 as diagnostic only unless later evidence shows a clear net gain on a fresh subset.

#### Next steps
Stop adding beam selector guards for now. If continuing DataBench accuracy work, mine the remaining `portfolio_v2_beam_v1` dev500 errors and focus on one recurring high-impact failure category rather than broader portfolio/beam stacking.

### 2026-06-21 — Implemented multi-support audit v1

#### Task
Implement `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1`, a target-free audit layer for detecting false agreement in apparently strong DataBench evidence before spending on live evaluation.

#### Capability targeted
Data analysis / evidence calibration / verifier reliability / false multi-support reduction.

#### Context loaded
Read project memory/protocol files, current DataBench runtime/metrics/report code, saved dev500 predictions for `data_research_runtime_portfolio_v2_beam_v1`, and prior findings that `beam_v1` remains the current live winner.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added `multisupport_audit.py`, integrated a new audit mode into the portfolio+beam runtime, added prediction/report/metric fields, added `scripts/analyze_multisupport_failures.py`, and added unit/integration tests. The audit flags shared code shape, zero-row/count risk, ungrounded values, missingness without missingness ops, unique-count wrong-level risk, rank/common granularity risk, boolean polarity risk, aggregate zero/extreme risk, and selected propagated semantic-risk flags. Runtime selection remains target-free; target answers are used only in post-hoc metrics and replay reporting.

#### Results
Focused tests passed: 86/86. Offline replay over `runs/databench_qwen35_dev500_beam_v1_vs_v4_20260620_100642/data_research_runtime_portfolio_v2_beam_v1/predictions.jsonl` found 401 strong-support examples, 60 wrong strong-support examples, and 341 correct strong-support examples. After calibration, high/critical audit captured 15/60 wrong strong-support cases (25.0%) while flagging 39/341 correct strong-support cases (11.4% false-positive rate), passing the replay gate.

#### Error categories
E07 reasoning failure, E08 computation failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure.

#### Decision
The audit is allowed to proceed to a small live dev20 smoke because replay passed the pre-live gate. It is not yet promoted as an accuracy mode; promotion requires fresh dev100/dev250 evidence versus `data_research_runtime_portfolio_v2_beam_v1`.

#### Next steps
Run dev20 smoke comparing `data_research_runtime_portfolio_v2_beam_v1` and `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1`. Scale to dev100 only if live task-level changes show true fixes exceeding regressions.

### 2026-06-21 — Analyzed dev20 multi-support audit smoke

#### Task
Analyze the user-provided DataBench dev20 smoke run comparing current champion `data_research_runtime_portfolio_v2_beam_v1` with `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1`.

#### Capability targeted
Data analysis / evidence calibration / false multi-support detection.

#### Context loaded
Read the attached terminal output, current findings/ablation notes, and local predictions under `runs/databench_qwen35_dev20_multisupport_audit_v1`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Ran `scripts/compare_data_runs.py` over the saved baseline and audit predictions and inspected audit-triggered rows plus the two remaining errors.

#### Results
Both modes scored 18/20 accuracy (0.90), with no fixed or regressed tasks. Audit mode increased average latency from 36.30s/problem to 38.05s/problem. Audit was applicable on 14/20 examples, high-risk on 1/14 applicable examples, demoted one correct multi-support answer (`databench_013_002_Titanic`) to `audited_multi_support_risk`, triggered one repair, and selected zero repair answers. The remaining wrong multi-support error `databench_020_002_Titanic` returned `None` for a most-common/category question and was not flagged by audit v1.

#### Error categories
E06 parsing/output-format failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure.

#### Decision
Do not scale `multisupport_audit_v1` to dev100 yet as an accuracy candidate. The dev20 run is non-regressive but has no true-fix mechanism activity. The next improvement should add a conservative target-free null/empty-answer strong-support risk flag, then rerun dev20 or a small replay before dev100.

#### Next steps
Add `null_answer_multisupport_risk` for strong-support answers that are `None`, empty, or NaN on non-boolean category/rank/aggregate questions, then rerun dev20 smoke against `portfolio_v2_beam_v1`.

### 2026-06-21 — Implemented multi-support audit v1.1 null-answer guard

#### Task
Add a small isolated improvement to multi-support audit after the dev20 smoke missed a wrong strong-support `None` answer on a most-common/category question.

#### Capability targeted
Data analysis / evidence calibration / false multi-support repair.

#### Context loaded
Read project memory/protocol files, `multisupport_audit.py`, data runtime mode routing, existing audit tests, fake ablation integration tests, and saved dev500 replay artifacts.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Added `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` as a separate mode, leaving measured `multisupport_audit_v1` unchanged. The only new feature is `multisupport_audit_null_answer`, which enables `null_answer_multisupport_risk` for null-like answers on non-boolean lookup/rank/aggregate questions and lets the audit run on null-like `correlated_verification_agreement` cases. Updated offline replay script with `--enable-null-answer-risk`.

#### Results
Focused tests passed: 72 unit tests for audit/runtime and 13 metrics/integration/target-leak tests. Offline replay on saved dev500 champion predictions with null-answer risk enabled found 401 strong-support examples, 60 wrong strong-support examples, and 341 correct strong-support examples. High/critical capture improved from 15/60 to 18/60 wrong strong-support cases (30.0%) while correct strong-support false positives stayed at 39/341 (11.4%). Replay report written to `reports/multisupport_audit_v1_1_replay_dev500`.

#### Error categories
E06 parsing/output-format failure, E09 verification failure, E11 evaluation workflow risk, E12 data-analysis failure.

#### Decision
`multisupport_audit_v1_1` is eligible for a small live dev30 smoke against `portfolio_v2_beam_v1` and `multisupport_audit_v1`. Do not claim accuracy improvement from replay alone.

#### Next steps
Run DataBench dev30 comparing `data_research_runtime_portfolio_v2_beam_v1`, `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1`, and `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1`.

### 2026-06-21 — DataBench dev30 multi-support audit v1.1 smoke

#### Task
Run a small live dev30 smoke for the new null-answer audit variant against the current champion and the previous audit variant.

#### Capability targeted
Data analysis / evidence calibration / false multi-support repair.

#### Context loaded
Used the fresh run under `runs/databench_qwen35_dev30_multisupport_audit_v1_1_20260621_151358` and task-level comparison reports under `reports/dev30_multisupport_audit_v1_1_compare_20260621`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Ran live DataBench dev30 with `data_research_runtime_portfolio_v2_beam_v1`, `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1`, and `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1`. Compared task-level outputs with `scripts/compare_data_runs.py`.

#### Results
`portfolio_v2_beam_v1` scored 26/30 accuracy (0.867). `multisupport_audit_v1` also scored 26/30 with no fixes or regressions. `multisupport_audit_v1_1` scored 27/30 (0.900), fixing one task and regressing zero. The fixed task was `databench_020_002_Titanic`: the champion returned `None` with `primary_and_independent_verification_agree` / `multi_support`; v1.1 flagged `null_answer_multisupport_risk`, triggered simple alternate repair, and selected `female`, matching the target. Latency overhead versus champion was about +0.94s/problem on this slice.

#### Error categories
E06 parsing/output-format failure, E09 verification failure, E12 data-analysis failure, E15 cost/runtime failure.

#### Decision
`multisupport_audit_v1_1` passes dev30 smoke and can move to a larger validation slice. Next run should be dev100 or dev250 versus the champion and v1, not another broad heuristic stack.

#### Next steps
Run dev100 with `portfolio_v2_beam_v1`, `multisupport_audit_v1`, and `multisupport_audit_v1_1`; promote v1.1 only if true fixes exceed regressions and latency overhead remains small.

### 2026-06-21 — DataBench dev100 multi-support audit v1.1 validation

#### Task
Analyze the user-provided dev100 run comparing current champion `portfolio_v2_beam_v1`, `multisupport_audit_v1`, and `multisupport_audit_v1_1`.

#### Capability targeted
Data analysis / evidence calibration / false multi-support repair.

#### Context loaded
Read attached terminal output and local predictions under `runs/databench_qwen35_dev100_multisupport_audit_v1_1_20260621_162050`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Ran task-level comparisons with `scripts/compare_data_runs.py` and inspected changed rows.

#### Results
`portfolio_v2_beam_v1` scored 83/100. `multisupport_audit_v1` scored 82/100, with one apparent regression on `databench_066_007_Fifa`. `multisupport_audit_v1_1` scored 84/100, fixing one task versus champion with zero regressions and negligible latency overhead (+0.02s/problem). The fix was again `databench_020_002_Titanic`: champion returned `None` with `primary_and_independent_verification_agree` / `multi_support`; v1.1 flagged `null_answer_multisupport_risk`, triggered simple alternate repair, and selected `female`. Wrong strong-support count dropped from 9 in champion to 4 in v1.1.

#### Error categories
E06 parsing/output-format failure, E09 verification failure, E12 data-analysis failure.

#### Decision
`multisupport_audit_v1_1` has now passed dev30 and dev100 validation as a small positive accuracy module. It is eligible for dev250, but should still be framed as a targeted false-agreement repair, not a broad reasoning breakthrough.

#### Next steps
Run dev250 comparing only `portfolio_v2_beam_v1` and `multisupport_audit_v1_1`; promote if v1.1 remains non-regressive and true fixes exceed regressions.

### 2026-06-22 — DataBench dev250 multi-support audit v1.1 validation

#### Task
Analyze the user-provided dev250 run comparing current champion `portfolio_v2_beam_v1` against `multisupport_audit_v1_1`.

#### Capability targeted
Data analysis / evidence calibration / false multi-support repair.

#### Context loaded
Read attached terminal output and local predictions under `runs/databench_qwen35_dev250_multisupport_audit_v1_1_20260621_220642`.

#### Agents used
Main implementation agent following the agent-harness-research-loop workflow.

#### Actions
Ran task-level comparison with `scripts/compare_data_runs.py` and inspected changed rows plus remaining wrong strong-support cases.

#### Results
`portfolio_v2_beam_v1` scored 209/250 (0.836). `multisupport_audit_v1_1` scored 210/250 (0.840), fixing one task and regressing zero with no latency penalty. The single fix was again `databench_020_002_Titanic`: champion returned `None` with `primary_and_independent_verification_agree` / `multi_support`; v1.1 flagged `null_answer_multisupport_risk`, triggered simple alternate repair, and selected `female`. Wrong strong-support count dropped from 23 in champion to 14 in v1.1.

#### Error categories
E06 parsing/output-format failure, E09 verification failure, E12 data-analysis failure.

#### Decision
`multisupport_audit_v1_1` is a validated small positive DataBench module on dev30/dev100/dev250. The effect is real but narrow: it mainly fixes null-like false agreement, not broad reasoning quality. It can replace plain `portfolio_v2_beam_v1` as the current champion for local DataBench reporting, with careful wording.

#### Next steps
Do not stack more heuristics immediately. Mine the remaining 14 wrong strong-support examples in the dev250 v1.1 run and choose one recurring failure class before implementing another narrow audit rule.
