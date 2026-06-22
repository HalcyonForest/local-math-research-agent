# BENCHMARK_REGISTRY.md

This file tracks benchmark coverage, setup status, evaluation rules, and contamination risks.

## Benchmark selection principles

Use benchmarks that test distinct capabilities:

- software engineering
- ML engineering
- general tool-use research
- abstract reasoning
- data analysis
- custom hard problems

The harness should not optimize for a single benchmark only.

## Initial benchmark candidates

### GAIA

Capability:
General assistant tasks requiring reasoning, tool use, web browsing, and often multimodal handling.

Why relevant:
Useful for testing research ability, tool routing, source grounding, and multi-step information gathering.

Status:
candidate

Adapter status:
not implemented

Contamination risk:
medium/high depending on task visibility and web access.

### SWE-bench

Capability:
Software engineering issue resolution.

Why relevant:
Tests repo understanding, debugging, implementation, and patch validation.

Status:
candidate

Adapter status:
not implemented

Contamination risk:
medium/high because public issues and solutions may exist.

### MLE-bench

Capability:
Machine learning engineering.

Why relevant:
Tests data analysis, model training, experiment design, metrics, and Kaggle-style workflows.

Status:
candidate

Adapter status:
not implemented

Contamination risk:
medium/high because competitions and public solutions may exist.

### ARC-AGI

Capability:
Abstract reasoning, skill acquisition, adaptation to novel tasks.

Why relevant:
Tests hard abstract problem solving and generalization beyond natural-language knowledge.

Status:
candidate

Adapter status:
not implemented

Contamination risk:
depends on split and task visibility.

### Custom reasoning suite

Capability:
Locally generated math, logic, algorithmic, and abstraction tasks.

Why relevant:
Useful for fast ablations and contamination-controlled experiments.

Status:
planned

Adapter status:
not implemented

Contamination risk:
low if generated locally and kept private.

### Custom data-analysis suite

Capability:
EDA, leakage detection, validation design, metric selection, and modeling.

Why relevant:
Directly tests data-analysis ability.

Status:
planned

Adapter status:
not implemented

Contamination risk:
low if generated locally and kept private.

## Registry template

### Benchmark name

Capability:

Status:
candidate / active / deprecated

Adapter status:
not implemented / partial / complete

Splits:

Scoring:

Allowed tools:

Known risks:

Contamination notes:

Local setup:

Next action:
