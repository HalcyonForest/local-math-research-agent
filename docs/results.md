# Results

This project is an evaluation harness, not a leaderboard submission. Results are
local Qwen3.5-4B/Ollama runs and should be interpreted as scaffold comparisons
under fixed local conditions.

## MATH500-Style Reasoning

Model: `qwen3.5:4b` via Ollama. Dataset size: 500.

| Stage | Mode | Accuracy | Correct | Toolable accuracy | Non-toolable accuracy | Interpretation |
|---|---|---:|---:|---:|---:|---|
| Raw model | `bare` | 16.6% | 83/500 | 28.4% | 13.8% | Minimal direct-answer baseline. |
| Strong prompt | `strong_prompt` | 15.8% | 79/500 | 27.4% | 13.1% | Prompting alone did not improve this local model. |
| + Python/SymPy tools | `full_tools_no_repair` | 24.2% | 121/500 | 61.1% | 15.6% | Deterministic tool execution produced the largest MATH gain. |
| + naive repair | `full_tools_direct_repair` | 20.2% | 101/500 | 60.0% | 10.9% | Ungated direct repair hurt accuracy. |
| + compact strategy routing | `adaptive_tools_or_minimal_strategy` | 27.6% | 138/500 | 61.1% | 19.8% | Best MATH mode: route tools to toolable tasks and compact strategies to the rest. |

Main conclusion: most of the MATH gain came from deterministic tool execution
and adaptive routing. Naive self-repair was a negative result; strategy context
was useful only when compact and routed.

## DataBench200 Baseline Progression

Model: `qwen3.5:4b` via Ollama. Dataset: 200-task local DataBench-style CSV QA subset.

The clean baseline progression was run on the same 200-task subset:

| Stage | Mode | Accuracy | Correct | Format pass | Code success | Avg latency | Interpretation |
|---|---|---:|---:|---:|---:|---:|---|
| Raw model with data summary | `data_raw_with_data` | 0.0% | 0/200 | 18.0% | 0.0% | 19.80s | Schema/sample/stats alone are not enough without an answer contract or tools. |
| Strong prompt with data summary | `data_strong_prompt` | 36.0% | 72/200 | 100.0% | 0.0% | 9.87s | Strong output contract makes the prompt-only table baseline usable. |
| + pandas execution | `data_python_tool` | 66.5% | 133/200 | 84.0% | 84.5% | 18.00s | Executed pandas code gives the main DataBench jump. |
| + self-validation / research runtime | `data_research_runtime` | 72.5% | 145/200 | 93.5% | 90.0% | 32.20s | Adds schema artifacts, plan, verification, repair, hypothesis ledger, and evidence selection. |
| + portfolio / beam candidates | `data_research_runtime_portfolio_v2_beam_v1` | 82.5% | 165/200 | 98.0% | 90.0% | 46.15s | Adds compiler diagnostics, semantic repair, portfolio arbitration, and beam candidates. |
| + false-consensus audit | `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` | 83.0% | 166/200 | 98.0% | 90.5% | 46.40s | Current local champion; small audit gain plus better false-agreement diagnostics. |

Main conclusion: the biggest DataBench gain comes from local tool execution,
then from portfolio/beam candidate selection. The audit layer is useful, but its
aggregate +0.5pp on 200 tasks should be framed as a diagnostic false-consensus
case study rather than a broad accuracy breakthrough.

## DataBench Champion Comparison

Model: `qwen3.5:4b` via Ollama. Dataset size: 250.

| Mode | Accuracy | Code success | Evidence-supported rate | Avg latency | Notes |
|---|---:|---:|---:|---:|---|
| `data_research_runtime_portfolio_v2_beam_v1` | 83.6% | 92.0% | 98.4% | 45.64s | Current beam/portfolio baseline. |
| `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` | 84.0% | 91.2% | 98.8% | 45.59s | Fixed one false multi-support case, zero regressions. |

The +0.4pp aggregate delta is below the rough uncertainty of a 250-task sample,
so it is not presented as a broad accuracy breakthrough. It is presented as a
case study in evidence calibration: independent candidate lanes can agree on the
same wrong grounding.

## Negative Results

| Experiment | Hypothesis | Result | Decision |
|---|---|---|---|
| `beam_v4` on dev500 | More guarded beam selection should beat beam v1. | Tied 81.2% vs 81.2%, slower by 5.35s/problem. | Do not promote. |
| `step_tools_v1` on dev250 | Grounding probe plus step contract should improve reasoning. | 82.0% baseline vs 72.0% step-tools, much slower. | Reject prompt-injection version. |
| Playbook v1 on dev20 | Task-specific procedural cards should beat controls. | Relevant playbooks did not beat random/wrong-domain controls. | Pause. |
| Compiler-only fallback | Deterministic query compiler can replace LLM answer. | Useful diagnostics, but unsafe as blind answer fallback. | Keep diagnostic/confirmation only. |
| Pattern runtime v1 | Pattern artifacts should improve MATH accuracy. | Instrumented but not a clear win. | Keep as research lane, not headline result. |

## Frozen Champion Statement

For public project positioning, the frozen DataBench champion is:

`data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1`

Further DataBench accuracy work is paused unless a new idea targets a
predeclared failure slice and clears the stop rule documented in the README.
