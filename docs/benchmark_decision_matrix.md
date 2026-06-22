# Benchmark Decision Matrix

The project uses MATH500 as the abstract-reasoning sandbox and adds one
data-analysis benchmark family to test whether the same runtime ideas transfer
to messy CSV/data-research tasks.

## Recommendation

Primary external benchmark target: **DAEval / InfiAgent-DABench-style CSV
tasks**.

Why:

- closed-form questions over local CSV files;
- natural fit for code execution and evidence artifacts;
- local subsets can run quickly on Qwen3.5/Qwen2.5 via Ollama;
- stronger interview signal than a toy custom dataset;
- less evaluation complexity than open-ended discovery benchmarks.

## Matrix

| Candidate | Local runtime cost | Scoring simplicity | Tool-use fit | Interview value | Integration risk | Decision |
|---|---:|---:|---:|---:|---:|---|
| InfiAgent-DABench / DAEval | Medium | High | High | High | Medium | Primary |
| DataBench | Low-Medium | High | Medium | Medium | Low-Medium | Fallback |
| DiscoveryBench-lite | Medium-High | Low-Medium | High | Very high | High | Stretch |
| DSBench / DataSciBench | High | Medium | High | High | High | Defer |
| BLADE / open-ended science tasks | High | Low | High | High | High | Defer |

## Local Subset Policy

Use a 20-50 task subset first. Include only tasks with:

- one natural-language question;
- one or more local CSV files;
- one deterministic closed-form target answer;
- no external web dependency;
- no target leakage in filenames, metadata, or prompt-visible context.

Avoid for the first sprint:

- visual-only tasks;
- long report-writing tasks;
- ambiguous business recommendations;
- tasks that require human judgment;
- notebooks or databases that need benchmark-specific execution wrappers.

## Runtime Comparison

Primary data modes:

| Mode | Purpose |
|---|---|
| `data_strong_prompt` | Prompt-only baseline over schema/stats context. |
| `data_python_tool` | One-shot generated pandas code plus execution. |
| `data_research_runtime` | Schema-first plan, primary code, independent verification, hypothesis ledger, evidence selector. |

## Success Criteria

Preferred:

- `data_research_runtime` improves accuracy or evidence-supported accuracy over
  `data_python_tool` on dev20/dev50.
- code execution success remains high.
- reports show schema artifacts, analysis plans, verification artifacts, and
  evidence-selected answers.

Acceptable:

- no accuracy gain, but traces show robust planning, execution, independent
  verification, and evidence selection on closed-form data tasks.

Failure:

- local models cannot reliably produce runnable code;
- benchmark packaging requires too much custom glue;
- evaluation requires manual judgment.
