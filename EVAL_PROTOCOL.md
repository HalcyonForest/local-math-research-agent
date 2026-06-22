# EVAL_PROTOCOL.md

## Purpose

This file defines how evaluations must be run and reported.

## Required metadata for every run

Every run must record:

- run_id
- timestamp
- benchmark
- split
- task_ids
- agent_config_id
- model
- tool configuration
- scaffold variant
- prompt/config version
- seed or randomness policy
- time limit
- cost limit if applicable
- raw trace path
- final answer
- parsed answer
- score
- error categories
- runtime
- cost estimate if available

## Required metadata for every evaluation

Every evaluation report must include:

- baseline score
- variant score
- benchmark name
- benchmark version or commit
- split
- number of tasks
- task sampling policy
- scoring script
- confidence interval or uncertainty estimate when possible
- cost/runtime comparison
- failure analysis
- contamination assessment
- verdict

## Metrics

Use metrics appropriate to the benchmark.

Possible metrics:

- exact match
- pass/fail
- pass@1
- pass@k
- patch resolved
- unit tests passed
- normalized score
- Kaggle metric
- calibration
- cost per solved task
- runtime per solved task
- tool error rate
- invalid output rate
- retry success rate
- verifier catch rate
- false-positive verifier rate

## Evaluation discipline

Do not compare runs unless all relevant variables are recorded.

Do not report improvement without a baseline.

Do not tune on final test data.

Do not silently change scoring.

Do not silently remove failed tasks.

Do not overwrite previous runs.

## Recommended evaluation stages

### Stage 1: Smoke tests

Small subset.
Goal: verify adapter, runner, scorer, and trace capture.

### Stage 2: Development subset

Stable task subset.
Goal: iterate on harness design.

### Stage 3: Validation subset

Less frequently used.
Goal: compare scaffold variants.

### Stage 4: Held-out evaluation

Rarely used.
Goal: estimate generalization.

## Evaluation report template

### Eval ID

### Hypothesis

### Baseline config

### Variant config

### Benchmark and split

### Task count

### Metrics

### Results

### Error analysis

### Cost/runtime

### Contamination assessment

### Verdict

### Next experiment
