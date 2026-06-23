# MATH Ablation Report

Model: `qwen3.5:4b` via Ollama. Dataset size: 500 MATH500-style tasks.

| Stage | Mode | Accuracy | Correct | Toolable accuracy | Non-toolable accuracy | Decision |
|---|---|---:|---:|---:|---:|---|
| Raw model | `bare` | 16.6% | 83/500 | 28.4% | 13.8% | Direct baseline. |
| Strong prompt | `strong_prompt` | 15.8% | 79/500 | 27.4% | 13.1% | Prompt-only baseline; did not beat raw. |
| + Python/SymPy tools | `full_tools_no_repair` | 24.2% | 121/500 | 61.1% | 15.6% | Keep as tool-use baseline. |
| + naive repair | `full_tools_direct_repair` | 20.2% | 101/500 | 60.0% | 10.9% | Negative result; ungated repair hurt. |
| + adaptive routing | `adaptive_tools_or_minimal_strategy` | 27.6% | 138/500 | 61.1% | 19.8% | Best measured MATH mode. |

## Interpretation

The main lift came from deterministic execution and routing:

- Python/SymPy tools improved toolable tasks substantially.
- Naive direct repair reduced accuracy and should not be used as the headline
  self-validation story.
- Compact strategy context helped non-toolable tasks.
- Adaptive routing composed those effects better than always-on context.

## Public Claim

Safe claim:

> On a local Qwen3.5-4B MATH500-style run, Python/SymPy tool execution and
> adaptive routing improved accuracy from 16.6% raw / 15.8% strong-prompt
> baselines to 27.6%.

Avoid claiming SOTA or general mathematical reasoning ability.
