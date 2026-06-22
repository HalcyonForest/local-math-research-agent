# Data-Analysis Benchmark Adapter

This project includes a lightweight CSV/data-analysis benchmark path inspired by
InfiAgent-DABench / DAEval.

The goal is not to vendor the full external benchmark in this repository. The
goal is to make the math runtime extensible to data-driven research tasks:

```text
question + CSV files
  -> dataset schema artifacts
  -> column statistics artifacts
  -> analysis plan artifact
  -> generated Python/pandas analysis code
  -> independent verification code
  -> executed result
  -> hypothesis ledger
  -> evidence report
  -> evidence-based candidate selection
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
- `target`, `answer`, `gold`, `expected`, or `expected_answer`;
- `data_files`, `files`, `csv_files`, or `data_file`.

Paths are resolved relative to the manifest file.

## Preparing a Local Subset

Use a small local subset first. The helper script normalizes an existing local
manifest into this repository's `tasks.jsonl` contract and optionally copies CSV
files into the output directory:

```bash
.venv/bin/python scripts/prepare_data_benchmark_subset.py \
  --input /path/to/source_manifest_or_dir \
  --output-dir data/data_benchmark_subset \
  --source daeval_or_infiagent_dabench \
  --max-examples 50 \
  --copy-files
```

The script does not download benchmark data. It validates local file references,
writes `tasks.jsonl`, and creates a small README documenting source and task
count.

## Modes

| Mode | Description |
|---|---|
| `data_strong_prompt` | Gives the model compact schema/stats/sample context and asks for one final answer. |
| `data_python_tool` | Asks the model to write Python code, executes it, and scores the printed answer. |
| `data_research_runtime` | Builds an analysis plan, executes primary pandas code, runs independent verification code when available, records a hypothesis ledger, and selects the final answer by evidence. |

`data_research_runtime` is intentionally not just a longer prompt. Its reports
separate:

- analysis plan rate;
- independent verification rate;
- verification pass rate;
- hypothesis ledger rate;
- evidence selection rate;
- evidence-supported answer rate.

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
  --benchmark-type data_analysis \
  --dataset /path/to/daeval_subset/tasks.jsonl \
  --max-examples 20 \
  --modes data_strong_prompt,data_python_tool,data_research_runtime \
  --output runs/daeval_qwen35_dev20
```

Start with 20-50 tasks. The point is to compare runtime behavior, code
execution success, evidence support, and latency before attempting a larger
benchmark run.
