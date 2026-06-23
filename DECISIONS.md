# DECISIONS.md

This file records durable architecture, research, data, and evaluation decisions.

## Decision template

### Decision YYYY-MM-DD-001: Title

#### Context
Why this decision was needed.

#### Decision
What was decided.

#### Alternatives considered
Other options and why they were rejected.

#### Consequences
What this changes.

#### Status
active / superseded / deprecated

## Initial decisions

### Decision 001: Build benchmark-driven agent harness

#### Context
The project needs a systematic way to improve agent reasoning, research, and data-analysis ability.

#### Decision
Build a harness that runs agents on benchmark tasks, captures traces, scores results, analyzes failures, and supports controlled ablations.

#### Alternatives considered
Using informal prompt iteration only.

#### Consequences
Every major improvement should become a measured experiment.

#### Status
active

### Decision 002: Separate architecture, evaluation, reasoning, data, error analysis, contamination, and implementation roles

#### Context
Agent harness work mixes research design, code, metrics, benchmark adapters, and failure analysis.

#### Decision
Create specialized subagents for each function.

#### Alternatives considered
One generic agent for all work.

#### Consequences
Complex work should spawn specialized agents and synthesize outputs.

#### Status
active

### Decision 2026-06-15-001: Use explicit project memory and agent harness workflow

#### Context
The repository needs durable, repo-local operating rules for AI agent harness research that survive across conversations and runs.

#### Decision
Use explicit memory files, benchmark registry, evaluation protocol, error taxonomy, custom subagents, and the agent-harness-research-loop skill as the default workflow for substantial tasks.

#### Alternatives considered
Continuing to rely on chat memory and ad hoc prompts.

#### Consequences
Future benchmark work should update memory, record decisions, define ablations, and use specialized agent roles.

#### Status
active

### Decision 2026-06-15-002: Treat expert knowledge as ablation-controlled procedural cards

#### Context
The project needs a way to test whether high-quality research/data-analysis advice helps small local models without turning the runtime into a long prompt or uncontrolled RAG system.

#### Decision
Represent expert knowledge as compact, task-triggered procedural cards with random and wrong-domain controls. Cards are prompt context only and must not count as evidence for candidate selection.

#### Alternatives considered
Dumping long expert notes into the prompt or adding unscored retrieval over arbitrary web/blog text.

#### Consequences
Expert knowledge can be evaluated with controlled modes and context budget metrics before any larger external corpus ingestion.

#### Status
active

### Decision 2026-06-15-003: Add deterministic query compiler as separate evidence lane

#### Context
DataBench dev50 failures showed that small local models often execute Python successfully but ground the question to the wrong column, value, filter, aggregation, or answer type.

#### Decision
Add a target-free Data Research Compiler that creates grounded query candidates from question text and CSV schema/value space. Compiler evidence is separate from LLM/tool evidence; compiler agreement alone is finite support, not formal or oracle evidence.

#### Alternatives considered
Adding more prompt text, larger expert-card retrieval, or relying on a second LLM verification pass.

#### Consequences
The harness can now test whether deterministic schema/value search improves local data-analysis agents beyond LLM-written pandas code.

#### Status
active

### Decision 2026-06-16-001: Separate evidence-supported accuracy from independent verification

#### Context
DataBench runs showed that executed code support, independent verification, compiler agreement, and correlated primary/verification agreement were being compressed into broad verified/evidence fields.

#### Decision
Report split evidence metrics and demote suspicious correlated verification agreement to finite support. Keep `verified_accuracy` only as a backward-compatible evidence-supported field, and use `independent_verified_accuracy` for claims about independent confirmation.

#### Alternatives considered
Continuing to treat any primary/verification agreement as `multi_support`.

#### Consequences
Accuracy claims become more conservative and easier to defend. Some previous `multi_support` examples may move to `correlated_verification_agreement`.

#### Status
active

### Decision 2026-06-16-002: Keep compiler diagnostic unless validation supports answer replacement

#### Context
Compiler-only dev results showed useful traces but also risk of low-confidence deterministic false answers.

#### Decision
`data_research_runtime_compiler` may use compiler evidence to confirm runtime answers or flag disagreement, but it must not replace an unverified runtime answer unless later dev100 evidence shows `compiler_supported_accuracy >= 0.5`.

#### Alternatives considered
Using compiler output as a fallback whenever LLM code failed.

#### Consequences
Compiler v2 prioritizes eval validity and error analysis over short-term accuracy gains.

#### Status
active

### Decision 2026-06-17-001: Freeze broad portfolio heuristics and add failed-only repair gate

#### Context
Portfolio-style semantic arbitration can improve replayed development examples but risks unstable regressions on fresh validation. The project needs accuracy modules that are narrower, cheaper, and easier to defend.

#### Decision
Freeze `data_research_runtime_portfolio_v2` as experimental until fresh tail50/dev100 evidence supports it. Add `data_research_runtime_failed_only_repair_v1`, which only runs a simple alternate pandas repair when the normal research runtime has failed/no-code/empty evidence, and add canary replay before larger evaluations.

#### Alternatives considered
Continuing to stack portfolio heuristics or letting compiler evidence replace runtime answers broadly.

#### Consequences
Future DataBench scaffold changes must pass canary/failure replay first. Failed-only repair can be promoted only if true fixes exceed regressions on fresh validation.

#### Status
active

### Decision 2026-06-17-002: Use playbooks as operational obligations, not evidence

#### Context
Expert cards and broad prompt advice are hard to defend unless they change concrete runtime behavior and beat random/wrong-domain controls. DataBench failures need task-specific grounding, output, and verification protocols without adding oracle-like evidence.

#### Decision
Add a markdown playbook engine for data-analysis tasks. Playbooks classify task types, inject compact obligations into primary and verification prompts, evaluate whether executed code satisfies those obligations, and trigger targeted repair only when obligations fail. Playbook context is procedural scaffold only and never counts as evidence.

#### Alternatives considered
Adding larger expert-note retrieval, expanding portfolio heuristics, or treating retrieved advice as evidence.

#### Consequences
Playbook modes must be evaluated against deterministic random and wrong-domain controls before any accuracy claim. Reports must show selected playbooks, context size, obligation pass rate, and repair rate.

#### Status
active

### Decision 2026-06-18-001: Cache frozen data-analysis modes across ablations

#### Context
Repeated DataBench ablations spend most wall-clock time rerunning unchanged baseline and frozen comparison modes. Interrupted runs also make repeated comparisons expensive.

#### Decision
Use a validated data-mode cache for frozen modes. By default, cache `data_strong_prompt`, `data_python_tool`, `data_research_runtime`, and `data_research_runtime_portfolio_v2`. Experimental modes remain uncached unless explicitly listed in config.

#### Alternatives considered
Always rerunning every mode, or adding partial in-place resume first.

#### Consequences
Live ablations can compare new modes against cached frozen baselines without burning hours. Cache hits must be recorded in mode output manifests. If a frozen mode implementation changes, the cache version or cache mode policy must be updated.

#### Status
active

### Decision 2026-06-22-001: Freeze DataBench micro-optimization as primary work

#### Context
DataBench scaffold work reached diminishing returns. The current champion
`data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` scored
210/250 versus 209/250 for `portfolio_v2_beam_v1`, which is useful as a
false-consensus case study but too small to sell as an aggregate breakthrough.

#### Decision
Stop DataBench accuracy chasing as the main project work. Freeze the current
champion for public positioning and prioritize results documentation, trace
observability, reproducibility commands, case studies, and failure-mode reports.

#### Alternatives considered
Continuing to add beam, audit, playbook, or semantic-risk variants for small
aggregate gains.

#### Consequences
New DataBench accuracy modules require a predeclared failure slice and a clear
promotion gate. Small deltas below measurement resolution should be presented as
diagnostic case studies, not headline accuracy improvements.

#### Status
active

### Decision 2026-06-23-001: Report public results as staged benchmark ladders

#### Context
Resume and GitHub positioning need to avoid misleading baseline choices. The
DataBench lane previously risked comparing the final audit mode only against an
already-strong portfolio/beam baseline, while the project story is stronger when
it shows every scaffold layer.

#### Decision
Use staged result ladders for public claims: raw/strong-prompt baselines, tool
execution, self-validation/research runtime, portfolio/beam selection, and final
audit. Keep small audit deltas framed as diagnostics, not broad aggregate
breakthroughs.

#### Alternatives considered
Claiming only `15.8% -> 27.6%` for MATH and `83.6% -> 84.0%` for DataBench, or
using a no-data raw baseline as the DataBench headline.

#### Consequences
README, reports, and resume bullets should emphasize MATH500 `16.6%/15.8% ->
27.6%` and DataBench200 `36.0% -> 83.0%`, with raw-with-data included as a
lower-bound baseline and audit gains described as failure-analysis value.

#### Status
active
