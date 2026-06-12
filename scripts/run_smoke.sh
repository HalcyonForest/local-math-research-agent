#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m langgraph_math_research_agent.cli smoke-test --output runs/smoke_fake
