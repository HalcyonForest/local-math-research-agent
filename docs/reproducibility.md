# Reproducibility

This project is designed to make scaffold comparisons auditable. It records
predictions, traces, metrics, manifests, and comparison reports.

## Local Setup

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
```

For local Qwen runs:

```bash
ollama pull qwen3.5:4b
ollama serve
```

## Fast Checks

```bash
make test
make smoke
```

The smoke test uses the deterministic fake model and should not require Ollama.

## Small DataBench Run

```bash
make eval-databench-25
```

This writes to a timestamped output directory under `runs/` and should not
overwrite previous runs.

## Existing Champion Trace Viewer

```bash
make trace-viewer-dev250
```

This reads an existing dev250 champion prediction file and writes:

```text
reports/databench_dev250_trace_viewer.html
```

## Existing Champion Comparison

```bash
make compare-databench-dev250
```

This regenerates a comparison report between:

- baseline: `data_research_runtime_portfolio_v2_beam_v1`;
- variant: `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1`.

## Output Policy

Live eval runs should write to fresh timestamped directories. The data-analysis
runner fails fast when a mode output already has `predictions.jsonl`, unless a
validated cache/recovery path is explicitly used.

Do not compare runs unless these are recorded:

- model and provider;
- benchmark and subset;
- task count and task ids;
- scaffold mode;
- config path;
- output path;
- scorer behavior;
- runtime and tool settings;
- target-leak policy.

## Runtime Expectations

Approximate local Qwen3.5-4B DataBench runtime observed on this machine:

- `data_python_tool`: about 15-20s/problem;
- `data_research_runtime`: about 25-35s/problem;
- portfolio/beam modes: often 45-55s/problem.

Use fake-model smoke tests and saved-report tooling for documentation work.
Avoid large evals unless the hypothesis has a predeclared failure slice.
