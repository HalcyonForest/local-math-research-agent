# Results

This project is an evaluation harness, not a leaderboard submission. Results are
local Qwen3.5-4B/Ollama runs and should be interpreted as scaffold comparisons
under fixed local conditions.

## MATH500-Style Reasoning

Model: `qwen3.5:4b` via Ollama. Dataset size: 500.

| Mode | Accuracy | Toolable accuracy | Non-toolable accuracy | Interpretation |
|---|---:|---:|---:|---|
| `strong_prompt` | 15.8% | 27.4% | 13.1% | Prompt-only baseline. |
| `full_tools_no_repair` | 24.2% | 61.1% | 15.6% | Python/SymPy tools provide the largest gain. |
| `strategy_paradigms_minimal` | 21.4% | 28.4% | 19.8% | Compact strategy context helps non-toolable tasks. |
| `adaptive_tools_or_minimal_strategy` | 27.6% | 61.1% | 19.8% | Best MATH mode: route tools to toolable tasks and compact strategies to the rest. |
| `pattern_runtime_only` | 18.2% | 30.5% | 15.3% | Pattern artifacts were instrumented but not a clear win. |
| `adaptive_tools_or_strategy_or_pattern` | 27.4% | 61.1% | 19.5% | Similar to the best mode, but pattern context did not add value. |

Main conclusion: most of the MATH gain came from deterministic tool execution
and adaptive routing. Strategy context was only useful when compact and routed.

## DataBench Baseline Progression

Model: `qwen3.5:4b` via Ollama. Dataset: DataBench-style CSV QA subset.

The clean baseline progression was run on dev50:

| Mode | Accuracy | Code success | Evidence-supported rate | Avg latency |
|---|---:|---:|---:|---:|
| `data_strong_prompt` | 32.0% | 0.0% | 0.0% | 6.84s |
| `data_python_tool` | 70.0% | 94.0% | 90.0% | 15.25s |
| `data_research_runtime` | 72.0% | 94.0% | 96.0% | 28.94s |

Main conclusion: pandas execution is a strong baseline. Research runtime adds
observability, verification, and evidence structure, but it must justify extra
latency with controlled ablations.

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
