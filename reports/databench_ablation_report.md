# DataBench Ablation Report

Model: `qwen3.5:4b` via Ollama. Benchmark: DataBench-style closed-form CSV QA.

## DataBench200 Baseline Progression

Clean progression run on the same 200-task local DataBench-style CSV-QA subset:

| Stage | Mode | Accuracy | Correct | Format pass | Code success | Evidence-supported rate | Avg latency |
|---|---|---:|---:|---:|---:|---:|---:|
| Raw model with data summary | `data_raw_with_data` | 0.0% | 0/200 | 18.0% | 0.0% | 0.0% | 19.80s |
| Strong prompt with data summary | `data_strong_prompt` | 36.0% | 72/200 | 100.0% | 0.0% | 0.0% | 9.87s |
| + pandas execution | `data_python_tool` | 66.5% | 133/200 | 84.0% | 84.5% | 83.0% | 18.00s |
| + self-validation / research runtime | `data_research_runtime` | 72.5% | 145/200 | 93.5% | 90.0% | 92.0% | 32.20s |
| + portfolio / beam candidates | `data_research_runtime_portfolio_v2_beam_v1` | 82.5% | 165/200 | 98.0% | 90.0% | 98.0% | 46.15s |
| + false-consensus audit | `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` | 83.0% | 166/200 | 98.0% | 90.5% | 98.0% | 46.40s |

Interpretation:

- Schema/sample/stats without a strong answer contract or tools did not produce
  accepted answers.
- The largest gain came from local pandas execution.
- Research runtime added verification and evidence structure.
- Portfolio/beam produced the largest scaffold gain after tools.
- The false-consensus audit added only one task on this subset but improved
  trace-level diagnosis of wrong strong-support answers.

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

> On a 200-task local DataBench CSV-QA subset, the harness improved Qwen3.5-4B
> from 0.0% in a raw-with-data baseline and 36.0% in a strong-prompt baseline to
> 83.0% with pandas execution, research-runtime verification, portfolio/beam
> candidate selection, and false-consensus audit.

Unsafe claim:

> The audit v1.1 module materially improved aggregate DataBench accuracy.
