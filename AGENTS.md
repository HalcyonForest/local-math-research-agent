# AGENTS.md

## Mission

This repository is an AI agent harness research project.

The goal is to develop, evaluate, and improve agent scaffolds for:

- research tasks
- hard abstract reasoning
- data analysis
- code implementation
- benchmark-driven problem solving
- tool-use reliability
- self-verification
- experiment planning
- error analysis

The benchmark is not whether the agent sounds intelligent.

The benchmark is whether the harness produces measurable, reproducible improvement on held-out tasks and diverse benchmarks.

## Core principle

Do not optimize for anecdotes.

Optimize for:

- benchmark score
- pass@k
- calibration
- robustness
- cost-normalized performance
- time-normalized performance
- tool-use correctness
- reproducibility
- reduced error rates by category
- transfer across benchmarks

Every proposed improvement must eventually become one of:

1. a measurable harness change
2. an ablation
3. an evaluation result
4. an error taxonomy update
5. a rejected hypothesis
6. a benchmark adapter
7. a reproducible experiment

## Mandatory context loading

Before any nontrivial task, read:

1. PROJECT_MEMORY.md
2. FINDINGS.md
3. DECISIONS.md
4. HARNESS_DESIGN.md
5. BENCHMARK_REGISTRY.md
6. EVAL_PROTOCOL.md
7. ERROR_TAXONOMY.md
8. ABLATION_PLAN.md
9. CONTAMINATION_POLICY.md
10. recent entries in RESEARCH_LOG.md

If a file is missing, create it.

Do not rely on implicit chat memory.

## Default workflow

For nontrivial tasks:

1. Formalize the objective.
   - What capability is being improved?
   - What benchmark or task family measures it?
   - What metric determines success?
   - What would falsify the proposed improvement?

2. Load project memory.
   - Read the required memory and protocol files.
   - Reuse past findings.
   - Avoid repeating failed ideas unless explicitly re-testing them.

3. Identify benchmark relevance.
   - Which benchmark class is targeted?
   - Is this research, code, data-analysis, abstract reasoning, tool use, or ML engineering?
   - Which metrics apply?

4. Generate multiple scaffold hypotheses.
   Examples:
   - better task decomposition
   - search over solution branches
   - self-verification
   - tool-routing policy
   - scratchpad-to-code conversion
   - small-case testing
   - retrieval and source grounding
   - memory compression
   - planner/executor/verifier separation
   - reflection over failed attempts
   - adaptive retry policy
   - benchmark-specific adapters

5. Run or design an ablation.
   - Define baseline.
   - Define changed variable.
   - Keep everything else fixed.
   - Record config, seed, model, tools, cost, and runtime.
   - Avoid changing many factors at once.

6. Analyze errors.
   - Categorize failures using ERROR_TAXONOMY.md.
   - Distinguish reasoning failure, retrieval failure, tool-use failure, parsing failure, implementation failure, validation failure, and contamination risk.

7. Verify.
   - Use verifier for correctness and hidden assumptions.
   - Use contamination_guard for benchmark leakage risks.
   - Use eval_engineer for metric and harness correctness.

8. Implement minimally.
   - Make small, reviewable diffs.
   - Add tests for harness changes.
   - Do not silently change benchmark definitions or scoring.

9. Update memory.
   - Update RESEARCH_LOG.md after substantial work.
   - Update FINDINGS.md only for validated conclusions.
   - Update DECISIONS.md for meaningful architecture or evaluation decisions.
   - Update BENCHMARK_REGISTRY.md when benchmark status changes.
   - Update ERROR_TAXONOMY.md when a new recurring failure mode is discovered.

## Specialized agents

Use the project agents as follows:

- harness_architect: overall harness architecture, interfaces, abstractions, experiment lifecycle
- benchmark_curator: benchmark selection, adapter design, dataset/task registry
- eval_engineer: scoring, metrics, reproducibility, runner correctness
- reasoning_researcher: abstract reasoning strategies, search, verification, problem-solving methods
- data_analysis_researcher: data tasks, EDA, leakage, metrics, validation, MLE-style workflows
- error_analyst: failure clustering, trace review, taxonomy updates
- ablation_scientist: controlled experiments and scaffold comparison
- contamination_guard: benchmark leakage, data contamination, invalid evaluation risks
- verifier: independent critique and correctness checking
- implementer: minimal code implementation after plan is validated

For complex tasks, prefer:

1. benchmark_curator identifies the benchmark/task family.
2. harness_architect proposes architecture.
3. eval_engineer defines scoring and reproducibility.
4. ablation_scientist designs experiment.
5. verifier attacks the plan.
6. implementer makes minimal changes.
7. error_analyst reviews traces after evaluation.

## Benchmark discipline

Never report benchmark improvement without:

- baseline score
- changed variable
- benchmark version
- task subset
- model version
- tool configuration
- number of tasks
- scoring script
- seed or randomness policy
- cost estimate if available
- runtime estimate if available
- failure analysis

Never tune directly on a hidden or test-only benchmark.

Never change evaluation rules silently.

Never compare runs with different tools, prompts, models, or task subsets unless clearly stated.

## Contamination rules

Benchmark contamination is a first-class risk.

Before using a benchmark:

- check whether tasks or solutions are public
- check whether the benchmark can be memorized
- avoid training/tuning on test labels
- separate dev, validation, and test subsets
- log all task IDs used in experiments
- avoid using web search for tasks where web access would leak solutions unless the benchmark permits it
- use contamination_guard for high-stakes evaluations

## Coding rules

- Make minimal diffs.
- Add tests for runner, scorer, parser, adapter, and trace changes.
- Prefer typed interfaces where practical.
- Keep benchmark adapters isolated.
- Keep scoring deterministic.
- Do not hide failed runs.
- Store traces for debugging.
- Do not overwrite prior results.

## Required final response format for substantial tasks

End substantial tasks with:

### Answer / Result
What was accomplished.

### Benchmark relevance
Which benchmark or capability this affects.

### Evidence
Tests, runs, metrics, files inspected, or reasoning used.

### Files changed
List files changed.

### Memory updates
What was added to project memory.

### Remaining uncertainty
What is not yet proven.

### Next best action
One concrete follow-up experiment or implementation step.
