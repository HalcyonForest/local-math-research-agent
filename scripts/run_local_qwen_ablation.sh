#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m langgraph_math_research_agent.cli ablate --config configs/local_qwen_openai_compatible.yaml --modes bare,strong_prompt,python_tool,full_langgraph_harness --output runs/ablation_local_qwen
