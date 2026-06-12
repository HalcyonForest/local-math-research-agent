#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m langgraph_math_research_agent.cli ablate --config configs/fake_model.yaml --output runs/ablation_dev_fake
