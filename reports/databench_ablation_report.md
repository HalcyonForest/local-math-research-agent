# DataBench Ablation Report

Model: `qwen3.5:4b` via Ollama. Benchmark: DataBench-style closed-form CSV QA.

## Baseline Progression

Clean progression run on dev50:

| Mode | Accuracy | Code success | Evidence-supported rate | Avg latency |
|---|---:|---:|---:|---:|
| `data_strong_prompt` | 32.0% | 0.0% | 0.0% | 6.84s |
| `data_python_tool` | 70.0% | 94.0% | 90.0% | 15.25s |
| `data_research_runtime` | 72.0% | 94.0% | 96.0% | 28.94s |

## Champion Comparison

Run: `runs/databench_qwen35_dev250_multisupport_audit_v1_1_20260621_220642`

| Mode | Accuracy | Code success | Evidence-supported rate | Avg latency | Notes |
|---|---:|---:|---:|---:|---|
| `data_research_runtime_portfolio_v2_beam_v1` | 83.6% | 92.0% | 98.4% | 45.64s | Beam/portfolio baseline. |
| `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` | 84.0% | 91.2% | 98.8% | 45.59s | One fix, zero regressions. |

The fixed task was `databench_020_002_Titanic`, where the baseline selected
`None` under strong-looking evidence and the audit-triggered repair selected
`female`.

## Beam v4 Negative Result

Run: `runs/databench_qwen35_dev500_beam_v1_vs_v4_20260620_100642`

| Mode | Accuracy | Avg latency | Decision |
|---|---:|---:|---|
| `data_research_runtime_portfolio_v2_beam_v1` | 81.2% | 47.13s | Keep as baseline. |
| `data_research_runtime_portfolio_v2_beam_v4` | 81.2% | 52.48s | Reject: tied and slower. |

## Step Tools Negative Result

Run: `runs/databench_qwen35_dev250_step_tools_v1_fresh`

| Mode | Accuracy | Avg latency | Decision |
|---|---:|---:|---|
| `data_research_runtime_portfolio_v2_beam_v2` | 82.0% | 51.66s | Baseline for this comparison. |
| `data_research_runtime_portfolio_v2_beam_v2_step_tools_v1` | 72.0% | 79.21s | Reject prompt-injection version. |

The step-tools implementation added grounding and step-output obligations to
the primary prompt. It increased observability but overloaded the local model.

## Stop Rule

Further DataBench accuracy work is paused. A new module should only be added if
it has a predeclared failure slice and one of:

- at least +1.5 to +2.0pp on a large same-subset comparison;
- at least five true fixes with low or zero regressions in the targeted slice;
- same accuracy with meaningfully lower latency/tool calls;
- a new benchmark capability not covered by MATH/DataBench.

## Public Framing

Safe claim:

> The DataBench lane demonstrates reproducible evaluation, pandas tool
> execution, evidence selection, portfolio/beam candidates, trace analysis, and
> a concrete false-consensus verification failure mode.

Unsafe claim:

> The audit v1.1 module materially improved aggregate DataBench accuracy.
