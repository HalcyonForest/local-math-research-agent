# Data Research Compiler

The Data Research Compiler is a target-free deterministic evidence lane for CSV/data-analysis tasks.

It is designed to test whether small local models improve when schema/value grounding and candidate program generation are moved out of the LLM.

## Modes

- `data_query_compiler_only`: zero-LLM deterministic compiler baseline.
- `data_research_runtime_compiler`: normal research runtime plus compiler evidence.

Existing modes remain valid baselines:

- `data_python_tool`
- `data_research_runtime`
- `data_research_runtime_expert_cards`

## What The Compiler Does

The compiler:

- scans CSV schemas and values;
- infers a narrow query intent from the question;
- grounds columns, values, thresholds, booleans, and simple time phrases;
- generates pandas candidate programs;
- executes candidates;
- selects an answer only when evidence passes answer-type and confidence gates.

Supported v1 intents:

- `exists`
- `count_filter`
- `unique_count`
- `mean`
- `sum`
- `min`
- `max`
- `argmin`
- `argmax`
- `most_common`
- `least_common`

## Evidence Policy

Compiler candidates are deterministic hypotheses, not oracle evidence.

- Compiler-only selection produces at most `finite_support`.
- Multiple compiler candidates agreeing does not become `multi_support`.
- `multi_support` requires agreement with independent runtime evidence.
- If compiler and runtime disagree, the compiler artifact is retained as contradiction/debug context.

## Evaluation Metrics

Predictions and metrics include:

- `compiler_candidate_count`
- `compiler_selected`
- `compiler_selection_basis`
- `compiler_intents`
- `compiler_grounding_confidence`
- `compiler_execution_success_count`
- `compiler_answer`
- `compiler_agrees_with_llm`
- `compiler_applicable_rate`
- `compiler_selection_rate`
- `compiler_execution_success_rate`
- `compiler_supported_accuracy`
- `compiler_llm_agreement_rate`
- `avg_compiler_candidate_count`

## Leak Policy

The compiler must not read:

- target answers;
- normalized targets;
- scorer outputs;
- hidden gold metadata;
- benchmark-specific answer recognizers.

Targets are used only after runtime execution for post-hoc scoring/reporting.
