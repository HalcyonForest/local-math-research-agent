# Interview Story

## HR Pitch

I built a Python-based evaluation and runtime system for local AI agents. It
lets small open-source models use tools, run code, verify answers, and compare
agent designs reproducibly. The project includes benchmark runs, ablation
reports, trace inspection, and failure analysis. It shows that I can build
reliable AI agent systems rather than only demos.

## Technical Recruiter Pitch

This is an eval-driven agent harness for local Qwen 4B-class models. It supports
Python/SymPy/pandas tools, runtime routing, candidate portfolio and beam
selection, independent verification, trace logging, target-leak controls, and
reproducible ablation reports. I used it to improve MATH-style reasoning from
15.8% to 27.6% and to build a DataBench CSV QA agent reaching 84.0% on dev250,
with documented failure modes and negative ablations.

## AI Agent Engineer Story

1. I started with a prompt-only local model baseline because I wanted to measure
   scaffold effects, not subjective answer quality.
2. On MATH-style tasks, Python/SymPy tool execution and adaptive routing moved
   Qwen3.5-4B from 15.8% to 27.6%.
3. I then added a DataBench CSV/table-QA lane because it better resembles
   data-analysis agents: schema grounding, pandas execution, verification, and
   answer selection.
4. The data runtime records schema/stat artifacts, generated code, execution
   results, independent verification, candidate evidence, risk flags, and run
   manifests.
5. Portfolio and beam candidates helped, but not every idea worked. Step-tool
   prompt injection hurt accuracy, beam v4 tied but was slower, and playbooks
   failed their first control gate.
6. The most interesting finding was false multi-support: multiple lanes can
   agree on the same wrong grounding. I added an audit layer that fixed a
   concrete null-like false-agreement case without regressions, but I do not
   overclaim the small aggregate delta.
7. The project is now packaged as an eval/observability harness: results,
   traces, failure taxonomy, reproducibility commands, and stop rules.

## Hiring Manager Framing

This project shows that I can own the quality loop for agent systems: define
benchmarks, build harnesses, instrument traces, compare versions, identify
regressions, analyze failures, and make shipping decisions. The main signal is
not a SOTA score. The signal is disciplined eval engineering under local-model
constraints.

## Objections And Answers

### Is this just Python around a model?

No. Python/pandas/SymPy tools are the execution substrate, but the project is
about the control and quality layer around them: routing, candidate generation,
evidence selection, independent verification, trace capture, ablations, and
failure analysis.

### Is the +0.4pp DataBench audit result meaningful?

Not as an aggregate accuracy breakthrough. On 250 tasks it is below statistical
resolution. It is meaningful as a case study: agreement can be false when all
candidate lanes share the same wrong grounding.

### Is this overfit to DataBench?

That is a real risk. I handle it by keeping manifests, separating development
results from claims, reporting negative results, using target-leak checks, and
freezing work when deltas fall below measurement resolution.

### Why local 4B models?

Local models make scaffold effects visible. Frontier models can mask weak
runtime design. The same harness can run stronger models later.

### What would you do next?

I would add a tiny stateful tool-use benchmark with a SQLite database and final
state scoring, but only after the current MATH/DataBench harness is packaged and
reproducible.
