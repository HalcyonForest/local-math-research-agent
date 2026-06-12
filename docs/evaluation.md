# Evaluation

The evaluation runner compares multiple runtime modes with the same model,
dataset, scorer, answer extractor, and random seed.

## Dataset Format

The local MATH500-style file uses JSONL records:

```json
{"id":"...","problem":"...","target":"...","subject":"...","difficulty":"...","source":"..."}
```

Targets are used only after graph execution for scoring and reports.

## Core Metrics

- `accuracy`
- `verified_accuracy`
- `runtime_verified_accuracy`
- `toolable_accuracy`
- `non_toolable_accuracy`
- `format_pass_rate`
- `avg_llm_calls`
- `avg_tool_calls`
- `selection_basis_counts`
- `strategy_injection_rate`
- `pattern_discovery_rate`
- `pattern_heavy_accuracy`

## Main Modes

| Mode | Purpose |
|---|---|
| `strong_prompt` | prompt-only baseline |
| `full_tools_no_repair` | deterministic tools and verifier gates, no repair loop |
| `strategy_paradigms_minimal` | one compact research-paradigm strategy card |
| `adaptive_tools_or_minimal_strategy` | tools for toolable tasks, strategies for non-toolable tasks |
| `pattern_runtime_only` | pattern artifacts without tools or strategy cards |
| `adaptive_tools_or_pattern` | deterministic tools plus routed pattern discovery |
| `adaptive_tools_or_strategy_or_pattern` | tools, routed strategies, and pattern discovery |
| `random_strategy_cards` | strategy retrieval control |
| `wrong_domain_strategy_cards` | strategy relevance control |

## Reproduction

Fake smoke:

```bash
.venv/bin/langgraph-math-agent ablate \
  --config configs/fake_model.yaml \
  --modes strong_prompt,full_tools_no_repair,adaptive_tools_or_minimal_strategy \
  --output runs/fake_smoke
```

Qwen3.5 MATH500-style run:

```bash
.venv/bin/langgraph-math-agent ablate \
  --config configs/local_qwen35_4b_fast.yaml \
  --dataset data/math500.jsonl \
  --split dev_500 \
  --max-examples 500 \
  --modes strong_prompt,full_tools_no_repair,strategy_paradigms_minimal,adaptive_tools_or_minimal_strategy,pattern_runtime_only,adaptive_tools_or_pattern,adaptive_tools_or_strategy_or_pattern,strategy_plus_pattern_no_tools \
  --output runs/qwen35_math500
```

## Report Files

```text
runs/<run_name>/
  ablation_table.md
  ablation_table.csv
  report.md
  strategy_retrieval_audit.md
  pattern_runtime_audit.md
  <mode>/
    predictions.jsonl
    traces.jsonl
    metrics.json
    reports/*.md
```

## Interpreting Results

Do not claim that strategy retrieval helps unless relevant strategy modes beat
random and wrong-domain controls on the same model/config. Do not claim pattern
runtime helps unless it beats tools-only or strategy-only baselines on the
target split.

The most useful split for this project is often non-toolable accuracy. Overall
accuracy can be dominated by deterministic toolable tasks.
