# Local Math Research Agent

Local-first LangGraph/LangChain research harness for testing whether an external
stateful runtime can make small local LLMs better at MATH-style reasoning and
data-analysis workflows.

The project wraps Qwen models served by Ollama with deterministic Python/SymPy
tools, Python/pandas data-analysis tools, verifier gates, candidate memory,
strategy-card retrieval, adaptive tool/strategy routing, pattern-discovery
artifacts, and target-leak-safe ablation reports.

> Core idea: keep the model small and local, then measure what the runtime adds:
> tools, verification, strategy retrieval, routing, artifacts, and evidence-based
> candidate selection.

MATH500 is the first measurable sandbox. A lightweight DAEval-style
CSV/data-analysis adapter is included as the second benchmark family for
research-agent workflows.

## Current Result

Latest local run: **Qwen3.5-4B via Ollama on MATH500**.

| Mode | Accuracy | Toolable | Non-toolable | What changed |
|---|---:|---:|---:|---|
| `strong_prompt` | 15.8% | 27.4% | 13.1% | Single strong prompt, no tools |
| `full_tools_no_repair` | 24.2% | 61.1% | 15.6% | Python/SymPy tools + verifier gates |
| `strategy_paradigms_minimal` | 21.4% | 28.4% | 19.8% | One compact research-paradigm card |
| `adaptive_tools_or_minimal_strategy` | **27.6%** | **61.1%** | **19.8%** | Tools for toolable tasks, strategies for non-toolable tasks |
| `pattern_runtime_only` | 18.2% | 30.5% | 15.3% | Pattern artifacts, no tools/strategies |
| `adaptive_tools_or_strategy_or_pattern` | 27.4% | 61.1% | 19.5% | Tools + minimal strategies + pattern artifacts |

Main observation:

- deterministic tools dominate toolable tasks;
- compact strategy retrieval improves non-toolable tasks for Qwen3.5;
- adaptive routing composes both effects better than always-on strategy context;
- pattern discovery v1 is instrumented, but not yet strong enough to beat the
  strategy-only adaptive route.

This is an evaluation harness, not a benchmark leaderboard submission. Results
are local, deterministic-temperature runs and should be re-run on your machine.

## Why This Exists

Small local models often fail hard mathematical problems for different reasons:

- arithmetic or symbolic manipulation mistakes;
- overlong or malformed final answers;
- weak ability to choose a problem-solving strategy;
- no persistent memory of failed attempts;
- no target-free verifier strong enough to reject unsupported repairs.

This repository tests a pragmatic alternative to "just use a bigger prompt":
move control flow, tools, memory, retrieval, artifacts, and verification into an
external LangGraph runtime.

## Architecture

```mermaid
flowchart TD
  START --> init["initialize_state_node"]
  init --> classify["problem_classifier_node"]
  classify --> adaptive["adaptive_router_node"]
  adaptive --> pattern_route["pattern_router_node"]
  pattern_route --> strategy_plan["strategy_orchestrator_node"]
  strategy_plan --> retrieve["strategy_retriever_node"]
  retrieve --> strategy_ctx["strategy_context_builder_node"]
  strategy_ctx --> pattern_run["pattern_discovery_node"]
  pattern_run --> pattern_ctx["pattern_context_builder_node"]
  pattern_ctx --> protocol_select["strategy_protocol_selector_node"]
  protocol_select --> protocol_exec["strategy_protocol_executor_node"]
  protocol_exec --> context["context_builder_node"]
  context --> cache["cache_lookup_node"]
  cache --> solver["solver_node"]
  solver --> tool_route["tool_router_node"]
  tool_route -->|tool needed| tool_exec["tool_executor_node"]
  tool_route -->|no tool| artifacts["artifact_writer_node"]
  tool_exec --> artifacts
  artifacts --> hypotheses["hypothesis_registry_node"]
  hypotheses --> verifier["verifier_node"]
  verifier --> finalizer["finalizer_node"]
  finalizer --> report["report_node"]
  report --> END
```

Key runtime components:

| Component | Purpose |
|---|---|
| `ResearchState` | Typed graph state with candidates, artifacts, traces, tool calls, verifier results, and routing metadata |
| Python/SymPy tools | Deterministic execution for arithmetic, algebraic, and symbolic subproblems |
| Verifier gates | Format checks, numeric equivalence, symbolic equivalence, runtime evidence |
| Candidate selector | Chooses by deterministic evidence, verifier support, pattern support, and conservative fallbacks |
| Strategy cards | Structured research paradigms and olympiad techniques stored as YAML |
| Adaptive router | Skips strategy context when tools already solved; injects compact strategies for non-toolable cases |
| Pattern artifacts | Small-case, modular, parity, difference-table, and counterexample artifacts |
| Data-analysis artifacts | Dataset schema, column stats, executed analysis code, result evidence |
| Reports | JSONL predictions/traces, metrics tables, per-run audits, and plots |

## Repository Layout

```text
src/langgraph_math_research_agent/
  graph/          LangGraph nodes, routers, state, strategy/pattern orchestration
  tools/          Python/SymPy tools and LangChain tool wrappers
  verification/   answer extraction, equivalence checks, evidence tiers
  memory/         artifacts, hypotheses, strategy cards, pattern artifacts
  patterns/       small-case, modular, parity, table, counterexample tools
  data_analysis/  CSV/data-analysis benchmark adapter and runtime
  evaluation/     ablations, metrics, reports, dataset loading
  models/         fake, Ollama, OpenAI-compatible adapters
data/
  math500.jsonl   local MATH500-style evaluation file
  strategies/     structured strategy-card YAML banks
configs/          fake model, Ollama, and local Qwen configs
tests/            unit and integration tests
```

## Install

Python 3.11+ is recommended.

```bash
git clone https://github.com/HalcyonForest/local-math-research-agent.git
cd local-math-research-agent

python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
```

Run the test suite:

```bash
.venv/bin/python -m pytest tests -q
```

## Local Model Setup

Install and run Ollama, then pull a local model:

```bash
ollama pull qwen3.5:4b
ollama serve
```

Quick smoke test with the deterministic fake model:

```bash
.venv/bin/langgraph-math-agent ablate \
  --config configs/fake_model.yaml \
  --modes strong_prompt,full_tools_no_repair,adaptive_tools_or_minimal_strategy \
  --output runs/fake_smoke
```

Data-analysis smoke test:

```bash
.venv/bin/langgraph-math-agent ablate \
  --config configs/fake_data_analysis.yaml \
  --modes data_strong_prompt,data_python_tool,data_research_runtime \
  --output runs/fake_data_analysis
```

Small local sanity run:

```bash
.venv/bin/langgraph-math-agent ablate \
  --config configs/local_qwen35_4b_fast.yaml \
  --dataset data/math500.jsonl \
  --split dev_50 \
  --max-examples 50 \
  --modes strong_prompt,full_tools_no_repair,adaptive_tools_or_minimal_strategy \
  --output runs/qwen35_dev50
```

Full MATH500-style run:

```bash
caffeinate -dimsu .venv/bin/langgraph-math-agent ablate \
  --config configs/local_qwen35_4b_fast.yaml \
  --dataset data/math500.jsonl \
  --split dev_500 \
  --max-examples 500 \
  --modes strong_prompt,full_tools_no_repair,strategy_paradigms_minimal,adaptive_tools_or_minimal_strategy,pattern_runtime_only,adaptive_tools_or_pattern,adaptive_tools_or_strategy_or_pattern,strategy_plus_pattern_no_tools \
  --output runs/qwen35_math500
```

## Ablation Modes

| Mode | Tools | Strategies | Pattern runtime | Intended comparison |
|---|---:|---:|---:|---|
| `strong_prompt` | No | No | No | Prompt-only baseline |
| `full_tools_no_repair` | Yes | No | No | Deterministic runtime/tool gain |
| `strategy_paradigms_minimal` | No | 1 compact card | No | Strategy text gain without tools |
| `adaptive_tools_or_minimal_strategy` | Yes | Routed | No | Main adaptive runtime |
| `pattern_runtime_only` | No | No | Yes | Pattern artifacts in isolation |
| `adaptive_tools_or_pattern` | Yes | No | Routed | Tools plus pattern artifacts |
| `adaptive_tools_or_strategy_or_pattern` | Yes | Routed | Routed | Full fast adaptive system |
| `random_strategy_cards` / `wrong_domain_strategy_cards` | Configurable | Control | No | Retrieval relevance controls |

Data-analysis modes:

| Mode | Code execution | Research artifacts | Intended comparison |
|---|---:|---:|---|
| `data_strong_prompt` | No | Dataset schema/stats context | Prompt-only data baseline |
| `data_python_tool` | Yes | Dataset schema/stats + executed code | Code-execution baseline |
| `data_research_runtime` | Yes | Schema/stats + generic research skills + evidence report | Research-agent data runtime |

## Output Artifacts

Each run writes:

```text
runs/<run_name>/
  ablation_table.md
  ablation_table.csv
  report.md
  strategy_retrieval_audit.md
  pattern_runtime_audit.md
  <mode>/
    predictions.jsonl
    traces.jsonl
    metrics.json
    reports/*.md
```

The important fields include:

- final answer, target answer, correctness;
- toolable/non-toolable split;
- selected strategy ids and context size;
- adaptive route and route reason;
- pattern artifact counts and kinds;
- evidence tier and verifier status;
- selected candidate reason.
- for data tasks: CSV schema/stats artifacts, generated analysis code, execution result, evidence report.

## Target-Leak Policy

The graph runtime must not use dataset targets for solving, routing,
verification, repair, strategy selection, pattern discovery, or finalization.

Allowed only after `graph.invoke` in evaluation/reporting:

- post-hoc scoring;
- normalized target;
- oracle-equivalence metrics;
- reports and aggregate accuracy.

Useful static check:

```bash
rg -n "target_answer|normalized_target|canonical_target|oracle|score_prediction|verify_candidate\\(" \
  src/langgraph_math_research_agent/graph \
  src/langgraph_math_research_agent/memory \
  src/langgraph_math_research_agent/tools \
  src/langgraph_math_research_agent/patterns
```

## Current Limitations

- Pattern discovery v1 produces artifacts, but most do not yet become candidate
  evidence. This is the next major engineering target.
- Random/wrong-domain strategy controls should be re-run for every new model and
  prompt-format change before claiming strategy relevance.
- SymPy verification does not prove arbitrary olympiad reasoning.
- Geometry and proof-like problems remain weak without a specialized formal or
  diagrammatic lane.
- MATH500 is a useful public benchmark slice, but not contamination-proof.

## Roadmap

- Improve pattern-artifact support so artifacts can actually select or reject
  candidates.
- Add richer target-free checkers for modular, parity, bounds, and small-case
  consistency.
- Add failed-attempt signatures to prevent repeated dead-end branches.
- Add theorem/identity KB retrieval with leakage flags.
- Run model sweeps across Qwen2.5, Qwen3.5, Phi, DeepSeek, and other local
  small reasoning models.
- Add optional Lean/mathlib side-lane for formally checkable fragments.

## License

MIT.
