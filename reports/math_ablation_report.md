# MATH Ablation Report

Model: `qwen3.5:4b` via Ollama. Dataset size: 500 MATH500-style tasks.

| Mode | Accuracy | Toolable accuracy | Non-toolable accuracy | Decision |
|---|---:|---:|---:|---|
| `strong_prompt` | 15.8% | 27.4% | 13.1% | Baseline. |
| `full_tools_no_repair` | 24.2% | 61.1% | 15.6% | Keep as tool-use baseline. |
| `strategy_paradigms_minimal` | 21.4% | 28.4% | 19.8% | Useful for non-toolable split. |
| `adaptive_tools_or_minimal_strategy` | 27.6% | 61.1% | 19.8% | Best measured MATH mode. |
| `pattern_runtime_only` | 18.2% | 30.5% | 15.3% | Instrumented, not promoted. |
| `adaptive_tools_or_strategy_or_pattern` | 27.4% | 61.1% | 19.5% | Near best, but pattern context did not add value. |

## Interpretation

The main lift came from deterministic execution and routing:

- Python/SymPy tools improved toolable tasks substantially.
- Compact strategy context helped non-toolable tasks.
- Adaptive routing composed those effects better than always-on context.
- Pattern discovery v1 produced artifacts but did not clearly improve candidate
  selection.

## Public Claim

Safe claim:

> On a local Qwen3.5-4B MATH500-style run, adaptive tool/strategy routing
> improved accuracy from 15.8% to 27.6% over a prompt-only baseline.

Avoid claiming SOTA or general mathematical reasoning ability.
