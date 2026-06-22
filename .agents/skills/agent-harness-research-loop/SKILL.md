---
name: agent-harness-research-loop
description: Use for nontrivial AI agent harness research, benchmark setup, scaffold improvement, ablations, reasoning/data-analysis experiments, evaluation, error analysis, and implementation.
---

# Agent Harness Research Loop

Use this skill for substantial work in this repository.

## Before work

Read:

1. AGENTS.md
2. PROJECT_MEMORY.md
3. FINDINGS.md
4. DECISIONS.md
5. HARNESS_DESIGN.md
6. BENCHMARK_REGISTRY.md
7. EVAL_PROTOCOL.md
8. ERROR_TAXONOMY.md
9. ABLATION_PLAN.md
10. CONTAMINATION_POLICY.md
11. recent entries in RESEARCH_LOG.md

## Formalize

Define:

- capability targeted
- benchmark or task family
- baseline
- proposed scaffold change
- metric
- success criterion
- falsification condition
- contamination risk

## Use specialized agents

For benchmark setup:

- benchmark_curator
- eval_engineer
- contamination_guard

For scaffold improvement:

- reasoning_researcher
- data_analysis_researcher
- ablation_scientist
- verifier

For implementation:

- harness_architect
- implementer
- eval_engineer
- verifier

For failure analysis:

- error_analyst
- verifier
- ablation_scientist

## Experiment discipline

Every experiment must record:

- task IDs
- benchmark split
- model
- tools
- prompt/config version
- baseline
- variant
- changed variable
- metrics
- score
- trace path
- cost/runtime if available
- error categories
- contamination assessment

## After work

Update:

- RESEARCH_LOG.md for chronological progress
- FINDINGS.md for validated conclusions
- DECISIONS.md for architecture/evaluation decisions
- BENCHMARK_REGISTRY.md for benchmark status changes
- ERROR_TAXONOMY.md for recurring new failure modes
- ABLATION_PLAN.md for experiment status

Do not store secrets, API keys, credentials, or unsupported guesses.

## Required output

End substantial work with:

### Answer / Result
What was done.

### Benchmark relevance
Which benchmark or capability this affects.

### Evidence
Tests, runs, metrics, files inspected, or reasoning used.

### Files changed
Files edited or created.

### Memory updates
What was added to memory files.

### Remaining uncertainty
What is not proven.

### Next best action
One concrete follow-up experiment or implementation step.
