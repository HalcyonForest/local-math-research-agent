# PROJECT_MEMORY.md

## Current objective

Build an AI agent harness for improving and evaluating agent abilities on research, hard abstract reasoning, data analysis, tool use, code implementation, and benchmark-driven problem solving.

The project should make it easy to:

- run agents on benchmarks
- capture traces
- score outputs
- compare scaffold variants
- run ablations
- analyze errors
- prevent contamination
- track cost and runtime
- convert failures into harness improvements

## Stable decisions

- AGENTS.md stores project operating rules.
- PROJECT_MEMORY.md stores durable context.
- RESEARCH_LOG.md stores chronological work.
- FINDINGS.md stores validated conclusions.
- DECISIONS.md stores architecture/evaluation decisions.
- HARNESS_DESIGN.md stores system architecture.
- BENCHMARK_REGISTRY.md stores benchmark coverage and status.
- EVAL_PROTOCOL.md stores evaluation rules.
- ERROR_TAXONOMY.md stores failure categories.
- ABLATION_PLAN.md stores experiment roadmap.
- CONTAMINATION_POLICY.md stores benchmark leakage rules.
- Custom agents live in .codex/agents/*.toml.
- Repeatable workflows live in .agents/skills/*/SKILL.md.
- Benchmark code lives under src/harness and benchmarks/.

## User preferences

- User wants a complete local-first setup.
- User wants permanent agents rather than repeated prompts.
- User wants persistent memory across the whole task.
- User wants benchmark-driven improvement, not vague agent ideology.
- User is interested in research, abstract hard problem solving, and data analysis.

## Harness philosophy

The harness should improve agents by forcing:

- explicit task formalization
- tool use when useful
- small-case testing
- branch search
- self-verification
- external verification
- controlled ablations
- trace analysis
- error taxonomy updates
- benchmark-grounded iteration

## Known risks

- Overfitting to benchmark examples.
- Data contamination from public solutions.
- Improving one benchmark while hurting generality.
- Confusing prompt polish with real improvement.
- Comparing runs with different hidden variables.
- Ignoring cost, latency, and tool-use failure.
- Failing to store traces and therefore failing to learn from errors.
