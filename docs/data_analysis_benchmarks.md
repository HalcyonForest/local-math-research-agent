# Data-Analysis Benchmark Adapter

This project includes a lightweight CSV/data-analysis benchmark path inspired by
InfiAgent-DABench / DAEval.

The goal is not to vendor the full external benchmark in this repository. The
goal is to make the math runtime extensible to data-driven research tasks:

```text
question + CSV files
  -> dataset schema artifacts
  -> column statistics artifacts
  -> optional research skill context
  -> generated Python/pandas analysis code
  -> executed result
  -> evidence report
  -> closed-form answer scoring
```

## Why This Benchmark Family

InfiAgent-DABench evaluates LLM agents on data-analysis tasks with code
execution over CSV-style data. This is a useful 80/20 bridge from MATH500 to
research-agent workflows without building custom synthetic market tasks.

References:

- InfiAgent-DABench project: https://infiagent.github.io/
- InfiAgent GitHub: https://github.com/InfiAgent/InfiAgent
- ICML paper page: https://proceedings.mlr.press/v235/hu24s.html

## Manifest Format

The adapter expects a JSONL manifest:

```json
{"id":"task_1","question":"What is the total revenue?","target":"840","data_files":["orders.csv"]}
```

Supported aliases:

- `question`, `instruction`, `problem`, or `query`;
- `target` or `answer`;
- `data_files`, `files`, `csv_files`, or `data_file`.

Paths are resolved relative to the manifest file.

## Modes

| Mode | Description |
|---|---|
| `data_strong_prompt` | Gives the model compact schema/stats/sample context and asks for one final answer. |
| `data_python_tool` | Asks the model to write Python code, executes it, and scores the printed answer. |
| `data_research_runtime` | Adds generic research skills and evidence reporting on top of executed analysis code. |

## Smoke Run

```bash
.venv/bin/langgraph-math-agent ablate \
  --config configs/fake_data_analysis.yaml \
  --modes data_strong_prompt,data_python_tool,data_research_runtime \
  --output runs/fake_data_analysis
```

## External DAEval/InfiAgent-DABench Usage

Prepare a small local subset as a JSONL manifest with CSV paths, then run:

```bash
.venv/bin/langgraph-math-agent ablate \
  --config configs/local_qwen35_4b_fast.yaml \
  --dataset /path/to/daeval_subset/tasks.jsonl \
  --max-examples 20 \
  --modes data_strong_prompt,data_python_tool,data_research_runtime \
  --output runs/daeval_qwen35_dev20
```

Start with 20-50 tasks. The point is to compare runtime behavior, code
execution success, evidence support, and latency before attempting a larger
benchmark run.

