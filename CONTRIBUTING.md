# Contributing

This repository is a research harness. Changes should preserve reproducibility,
target-leak safety, and ablation clarity.

## Development

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
.venv/bin/python -m pytest tests -q
```

## Rules for Runtime Changes

- Do not use target answers inside graph runtime code.
- Keep dataset targets restricted to post-hoc evaluation and reports.
- Add tests for any new graph route, verifier, selector rule, or ablation mode.
- Keep new context compact; small local models are sensitive to prompt noise.
- Add controls when claiming retrieval or strategy relevance.

## Target-Leak Check

Run this before opening a PR:

```bash
rg -n "target_answer|normalized_target|canonical_target|oracle|score_prediction|verify_candidate\\(" \
  src/langgraph_math_research_agent/graph \
  src/langgraph_math_research_agent/memory \
  src/langgraph_math_research_agent/tools \
  src/langgraph_math_research_agent/patterns
```

Any match in runtime code must be reviewed and documented as safe or fixed.
