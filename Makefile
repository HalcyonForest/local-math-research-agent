PYTHON := /Users/egortkachenko/.venv/bin/python
CLI := /Users/egortkachenko/.venv/bin/langgraph-math-agent
TS := $(shell date +%Y%m%d_%H%M%S)

.PHONY: test smoke eval-databench-25 compare-databench-dev250 trace-viewer-dev250

test:
	$(PYTHON) -m pytest tests -q

smoke:
	$(CLI) ablate \
		--config configs/fake_model.yaml \
		--modes strong_prompt,full_tools_no_repair,adaptive_tools_or_minimal_strategy \
		--output runs/fake_smoke_$(TS)

eval-databench-25:
	$(CLI) ablate \
		--config configs/local_qwen35_4b_data.yaml \
		--benchmark-type data_analysis \
		--dataset data/databench_subsets/dev50/tasks.jsonl \
		--max-examples 25 \
		--modes data_python_tool,data_research_runtime,data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1 \
		--output runs/databench_qwen35_dev25_packaging_$(TS)

compare-databench-dev250:
	$(PYTHON) scripts/compare_data_runs.py \
		--baseline runs/databench_qwen35_dev250_multisupport_audit_v1_1_20260621_220642/data_research_runtime_portfolio_v2_beam_v1/predictions.jsonl \
		--baseline-name data_research_runtime_portfolio_v2_beam_v1 \
		--variant data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1:runs/databench_qwen35_dev250_multisupport_audit_v1_1_20260621_220642/data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1/predictions.jsonl \
		--output-dir reports/dev250_multisupport_audit_v1_1_compare_packaging

trace-viewer-dev250:
	$(PYTHON) scripts/render_data_trace_viewer.py \
		--predictions runs/databench_qwen35_dev250_multisupport_audit_v1_1_20260621_220642/data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1/predictions.jsonl \
		--output reports/databench_dev250_trace_viewer.html \
		--max-rows 250
