# ERROR_TAXONOMY.md

This file defines failure categories for agent harness analysis.

## Core error categories

### E01: Task misunderstanding

The agent misunderstood the objective, constraints, or expected output.

### E02: Missing information

The agent lacked required information and failed to retrieve or infer it.

### E03: Retrieval failure

The agent searched poorly, used weak sources, missed primary sources, or failed to ground claims.

### E04: Tool-selection failure

The agent should have used a tool but did not, or used the wrong tool.

### E05: Tool-execution failure

The tool call, code execution, browser action, or external command failed.

### E06: Parsing/output-format failure

The answer was conceptually correct but not accepted due to formatting or parser mismatch.

### E07: Reasoning failure

The agent made an invalid inference, skipped a logical step, or accepted a false claim.

### E08: Computation failure

The agent made an arithmetic, statistical, coding, or numerical error.

### E09: Verification failure

The agent failed to check its answer, missed a counterexample, or accepted weak evidence.

### E10: Implementation failure

The agent wrote incorrect, incomplete, or non-integrated code.

### E11: Test/eval failure

The test or scoring setup was wrong, incomplete, flaky, or misleading.

### E12: Data-analysis failure

The agent missed leakage, invalid split, label issue, missingness, duplicates, or metric mismatch.

### E13: Overfitting

The agent exploited benchmark-specific quirks or tuned to the development set.

### E14: Contamination risk

The answer may rely on leaked benchmark solutions or public memorized data.

### E15: Cost/runtime failure

The agent solved the task but with unacceptable cost or latency.

### E16: Memory failure

The agent ignored previous findings, repeated failed work, or failed to update project memory.

## Error-analysis template

### Task ID

### Failure summary

### Error categories

### Root cause

### Evidence

### Fix candidate

### Harness change suggested

### Should this update FINDINGS.md?
yes / no
