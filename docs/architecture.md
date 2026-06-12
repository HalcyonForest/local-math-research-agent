# Architecture

The harness is an explicit LangGraph `StateGraph` over `ResearchState`. It is
not a generic agent executor. The model performs local reasoning steps; the
runtime owns routing, memory, tools, verification, candidate selection, and
reporting.

## Main Flow

```text
initialize_state
  -> problem_classifier
  -> adaptive_router
  -> pattern_router
  -> strategy_orchestrator
  -> strategy_retriever
  -> strategy_context_builder
  -> pattern_discovery
  -> pattern_context_builder
  -> strategy_protocol_selector
  -> strategy_protocol_executor
  -> context_builder
  -> cache_lookup
  -> solver
  -> tool_router
  -> tool_executor
  -> artifact_writer
  -> hypothesis_registry
  -> verifier
  -> finalizer
  -> report
```

Some modes disable parts of the graph through config: deterministic tools,
strategy retrieval, protocol execution, pattern discovery, repair, and
checkpoints.

## State

`ResearchState` stores:

- problem metadata and classification;
- model/runtime config;
- selected strategies and strategy context;
- selected protocols, protocol executions, and protocol artifacts;
- pattern artifacts and pattern context;
- candidates, evidence reports, tool calls, verifier results, and final answer;
- trace events and per-problem metrics.

State fields that can collect multiple records are append-oriented so runtime
branches do not silently overwrite useful artifacts or candidates.

## Adaptive Routing

The adaptive router decides whether to use:

- `tool_first`: deterministic tool evidence is strong enough;
- `strategy_first`: non-toolable or abstract problem;
- `tool_then_strategy`: partial tool evidence, then compact strategy context;
- `direct_prompt`: low confidence for both tools and strategies.

The main production-style route is `adaptive_tools_or_minimal_strategy`: tools
for toolable tasks, one compact research-paradigm card for non-toolable tasks.

## Strategy Memory

Strategy cards live in `data/strategies/*.yaml`. They are structured records
with:

- activation signals;
- procedures;
- anti-patterns;
- tags and domains;
- token budget.

The retrieval layer supports relevant, random, and wrong-domain controls.

## Pattern Runtime

Pattern discovery is a target-free deterministic lane. It can produce:

- small-case tables;
- difference tables;
- modular/parity observations;
- recurrence or fit candidates;
- counterexamples;
- pattern failures.

Pattern artifacts are injected compactly as hypotheses, not proof:

> Use pattern artifacts as hypotheses, not proof. Verify before final answer.

## Evidence and Selection

Candidate selection is conservative:

1. deterministic runtime-verified tool answer;
2. non-falsified candidate with stronger evidence tier;
3. checker/evidence verified candidate;
4. pattern-supported candidate;
5. majority or first valid fallback.

`target_answer` is not allowed in graph runtime selection. Dataset targets are
only used after graph execution for scoring and reports.

## Reports

Every ablation writes:

- `predictions.jsonl`;
- `traces.jsonl`;
- `metrics.json`;
- per-problem markdown reports;
- run-level audits for strategy and pattern modes.
