# Local Research-Agent Harness

I built this project to answer a practical agent-engineering question:

> When a small local model fails at hard reasoning or data analysis, which parts
> of an agent scaffold actually help, and which parts are just impressive-looking
> prompt machinery?

The result is a local-first evaluation and runtime harness for testing agent
scaffolds on MATH-style reasoning and CSV/data-analysis benchmarks. It runs
Qwen models through controlled benchmark lanes with Python, SymPy, pandas,
routing, candidate portfolios, beam candidates, verification gates, evidence
selection, run manifests, traces, and failure-mode reports.

This is not a leaderboard project. The goal is to make agent behavior
measurable, inspectable, reproducible, and hard to fool.

## 60-Second Story

I started from a prompt-only local model baseline, then built the runtime pieces
needed to turn "the model gave an answer" into an auditable agent execution:
tool routing, generated code execution, candidate memory, independent
verification, evidence-based selection, trace logging, and controlled ablations.

On MATH-style tasks, this moved Qwen3.5-4B from 15.8% to 27.6% by combining
Python/SymPy execution with adaptive routing. On DataBench-style CSV tasks, I
built a research runtime that inspects schemas, executes pandas, verifies
answers, tracks evidence, and audits false agreement between candidate lanes.

The main engineering lesson was not "add more agents." It was that agent
systems need measurement discipline: fixed subsets, target-leak controls,
manifested runs, trace inspection, negative results, and stop rules. Several
ideas that sounded good failed under ablation, and I kept those failures because
they make the project more useful and more honest.

## Why This Is Agent Engineering

This is more than attaching Python to a model. Python/SymPy/pandas are the
execution substrate; the agent engineering is the control layer around them:

- deciding when a task should use tools, strategies, portfolios, or beam
  candidates;
- converting model outputs into executable, scored, replayable artifacts;
- separating answer generation from verification and final selection;
- detecting when multiple "independent" lanes agree for the wrong reason;
- preventing target leakage and stale-result reuse;
- making every scaffold change compete against a baseline before it becomes a
  claim.

The project is designed to show the full quality loop: build a scaffold, run an
ablation, inspect traces, find regressions, reject weak ideas, and package the
result so another engineer can reproduce it.

## Headline Results

| Benchmark | Model | Baseline | Best measured mode | Result | Interpretation |
|---|---|---:|---:|---:|---|
| MATH500-style | Qwen3.5-4B via Ollama | `strong_prompt` 15.8% | `adaptive_tools_or_minimal_strategy` 27.6% | +11.8pp | Tool execution plus adaptive routing produced the main gain. |
| DataBench dev250 | Qwen3.5-4B via Ollama | `portfolio_v2_beam_v1` 83.6% | `portfolio_v2_beam_v1_multisupport_audit_v1_1` 84.0% | +0.4pp | Not statistically meaningful as an aggregate lift; useful as a false-consensus case study. |

The DataBench audit result fixed one concrete wrong `multi_support` answer with
zero regressions on dev250. I do not claim it as a broad accuracy breakthrough.
The stronger finding is that independent candidate lanes can agree on the same
wrong grounding/query, so agreement is not enough unless the evidence is also
audited. The +0.4pp DataBench delta is not statistically meaningful as an
aggregate claim.

## What This Project Demonstrates

- Benchmark-driven development instead of prompt anecdotes.
- Local small-model constraints where weak runtime design is visible.
- Python/SymPy and pandas tool execution with deterministic scoring.
- Target-leak-safe ablations and run manifests.
- Candidate memory, evidence tiers, verification gates, portfolio selection,
  and beam candidates.
- Trace-level observability: predictions, code, evidence basis, risk flags, and
  post-hoc error analysis.
- Negative results documented rather than hidden.

In interview terms, this project is meant to demonstrate that I can own the
engineering loop around agents: not only make an agent do something once, but
measure whether a scaffold improves behavior, explain why it failed, and keep
the system reproducible.

Key docs:

- [Results](docs/results.md)
- [Failure Modes](docs/failure_modes.md)
- [Reproducibility](docs/reproducibility.md)
- [Interview Story](docs/interview_story.md)
- [Architecture](docs/architecture.md)
- [Benchmark Decision Matrix](docs/benchmark_decision_matrix.md)

## Architecture

```mermaid
flowchart TD
  benchmark["Benchmark Runner<br/>dataset, split, manifest"] --> router["Runtime Router"]
  router --> tools["Tool Lanes<br/>Python/SymPy/Pandas"]
  router --> compiler["Compiler / Diagnostic Lane"]
  router --> beam["Portfolio / Beam Candidates"]
  tools --> evidence["Evidence Selector"]
  compiler --> evidence
  beam --> evidence
  evidence --> audit["Verifier + Risk Audit"]
  audit --> answer["Final Answer + Trace"]
  answer --> reports["Metrics / Reports / Failure Analysis"]
```

The important implementation idea is separation of concerns:

- the model proposes analysis code or reasoning;
- tools execute verifiable substeps;
- the runtime stores candidates and evidence;
- selectors choose supported answers;
- audits mark suspicious agreement;
- reports decide, post-hoc, whether a scaffold helped.

## Quick Start

Python 3.11+ is recommended.

```bash
git clone https://github.com/HalcyonForest/local-math-research-agent.git
cd local-math-research-agent

python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
```

Run tests:

```bash
make test
```

Run a deterministic smoke test:

```bash
make smoke
```

Render the static trace viewer from the existing DataBench dev250 champion run:

```bash
make trace-viewer-dev250
```

The generated HTML report is written to:

```text
reports/databench_dev250_trace_viewer.html
```

## Local Model Setup

Install Ollama and pull the local model used for the main results:

```bash
ollama pull qwen3.5:4b
ollama serve
```

Small MATH run:

```bash
.venv/bin/langgraph-math-agent ablate \
  --config configs/local_qwen35_4b_fast.yaml \
  --dataset data/math500.jsonl \
  --split dev_50 \
  --max-examples 50 \
  --modes strong_prompt,full_tools_no_repair,adaptive_tools_or_minimal_strategy \
  --output runs/qwen35_dev50_$(date +%Y%m%d_%H%M%S)
```

Small DataBench run:

```bash
make eval-databench-25
```

## Main Ablation Modes

MATH modes:

| Mode | Purpose |
|---|---|
| `strong_prompt` | Prompt-only baseline. |
| `full_tools_no_repair` | Python/SymPy execution without repair. |
| `strategy_paradigms_minimal` | Compact strategy-card context without tools. |
| `adaptive_tools_or_minimal_strategy` | Tools for toolable tasks, compact strategy context for non-toolable tasks. |
| `pattern_runtime_only` | Pattern artifacts in isolation. |
| `adaptive_tools_or_strategy_or_pattern` | Tools plus strategy/pattern routing. |

Data-analysis modes:

| Mode | Purpose |
|---|---|
| `data_strong_prompt` | Prompt-only table QA baseline. |
| `data_python_tool` | One-shot pandas code execution baseline. |
| `data_research_runtime` | Schema/stats artifacts, plan, code, independent verification, hypothesis ledger, evidence selector. |
| `data_research_runtime_portfolio_v2` | Adds guarded alternate candidates and portfolio arbitration. |
| `data_research_runtime_portfolio_v2_beam_v1` | Adds beam candidates with schema alias canonicalization. |
| `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` | Current local DataBench champion; audits false multi-support and null-like strong agreement. |

## Output Artifacts

Each ablation writes:

```text
runs/<run_name>/
  run_manifest.json
  ablation_table.md
  ablation_table.csv
  report.md
  <mode>/
    predictions.jsonl
    traces.jsonl
    metrics.json
    summary.md
```

The important fields include final answer, target answer, correctness, tool
calls, generated code, execution status, candidate evidence, selected evidence
basis, evidence tier, semantic risk flags, portfolio/beam/audit decisions, and
latency.

Generate a comparison report from existing dev250 predictions:

```bash
make compare-databench-dev250
```

Generate a trace viewer directly:

```bash
.venv/bin/python scripts/render_data_trace_viewer.py \
  --predictions runs/databench_qwen35_dev250_multisupport_audit_v1_1_20260621_220642/data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1/predictions.jsonl \
  --output reports/databench_dev250_trace_viewer.html \
  --max-rows 250
```

## Target-Leak Policy

The runtime must not use dataset targets for solving, routing, verification,
repair, strategy selection, pattern discovery, or finalization.

Targets are allowed only after execution for:

- post-hoc scoring;
- normalized target reporting;
- aggregate metrics;
- comparison reports;
- failure analysis.

Useful static check:

```bash
rg -n "target_answer|normalized_target|canonical_target|oracle|score_prediction|verify_candidate\\(" \
  src/langgraph_math_research_agent/graph \
  src/langgraph_math_research_agent/memory \
  src/langgraph_math_research_agent/tools \
  src/langgraph_math_research_agent/patterns \
  src/langgraph_math_research_agent/data_analysis
```

## What Did Not Work

Several plausible scaffold ideas were tested and rejected or paused:

- broad step-plan prompt injection hurt DataBench accuracy and latency;
- beam v4 tied beam v1 on dev500 but was slower;
- compiler-only was useful for diagnostics but unsafe as a blind fallback;
- playbooks did not beat controls on the first dev20 gate;
- longer strategy/pattern context did not beat compact adaptive routing on MATH.

These are part of the project, not footnotes: the harness is designed to find
and reject weak scaffolds before they become claims.

## Current Stop Rule

DataBench micro-optimization is no longer the main work. A new accuracy module
is only worth adding if it has a predeclared failure slice and one of:

- at least +1.5 to +2.0pp on a large same-subset comparison;
- at least five true fixes with low or zero regressions in the targeted slice;
- same accuracy with meaningfully lower latency/tool calls;
- a new benchmark capability that MATH/DataBench do not test.

## License

MIT.
