#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

"$ROOT/.venv/bin/langgraph-math-agent" ablate \
  --config "$ROOT/configs/fake_data_analysis.yaml" \
  --modes data_strong_prompt,data_python_tool,data_research_runtime \
  --output "$ROOT/runs/fake_data_analysis"
