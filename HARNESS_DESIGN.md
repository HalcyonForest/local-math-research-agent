# HARNESS_DESIGN.md

## Purpose

The harness exists to evaluate and improve AI agent scaffolds on diverse task families.

It should support:

- task loading
- benchmark adapters
- agent configuration
- tool configuration
- execution runners
- trace capture
- scoring
- error analysis
- ablation comparison
- reproducible reports

## Core abstractions

### Task

A task is a benchmark item or custom problem.

Required fields:

- task_id
- benchmark
- split
- prompt/input
- allowed_tools
- expected_output_format
- scoring_method
- metadata
- contamination_notes

### AgentConfig

An agent configuration defines:

- model
- system/developer instructions
- tools
- memory policy
- planning strategy
- verification strategy
- retry policy
- output parser
- cost/runtime limits

### Run

A run is one execution of one agent config on one task.

Required fields:

- run_id
- task_id
- agent_config_id
- timestamp
- seed/randomness policy
- tool config
- raw trace
- final answer
- parsed answer
- score
- errors
- cost
- runtime

### Evaluation

An evaluation is a collection of runs over a benchmark subset.

Required fields:

- eval_id
- benchmark
- split
- task_ids
- agent_config_id
- baseline_config_id if applicable
- metrics
- aggregate results
- failure analysis
- reproducibility notes

### Ablation

An ablation compares two or more agent configs where one variable changes.

Required fields:

- hypothesis
- baseline
- variant
- controlled variables
- benchmark subset
- metrics
- result
- verdict
- next experiment

## Initial scaffold variants

Start with these variants:

1. baseline_direct
   - Direct answer with minimal scaffolding.

2. plan_execute
   - Agent writes plan, then executes.

3. plan_execute_verify
   - Agent plans, executes, then verifies.

4. branch_search
   - Agent generates multiple solution routes and selects.

5. tool_first
   - Agent strongly prefers code/search/tools for verifiable claims.

6. small_case_reasoner
   - Agent builds toy cases before solving abstract tasks.

7. researcher_verifier_pair
   - Researcher solves, verifier attacks.

8. memory_augmented
   - Agent reads project findings and prior failure patterns before solving.

## Design rules

- Keep benchmark adapters isolated.
- Keep scoring deterministic.
- Keep prompts/configs versioned.
- Capture raw traces.
- Never overwrite past runs.
- Store enough metadata to reproduce results.
- Optimize for learning from failures, not only for final scores.
