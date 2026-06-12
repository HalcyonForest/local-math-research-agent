# Limitations

- MATH500 is a useful public evaluation slice, but it is not
  contamination-proof.
- The harness includes target answers in dataset files for post-hoc scoring;
  graph runtime code must not read them for solving, routing, verification, or
  finalization.
- Qwen3.5-4B shows a useful adaptive-strategy signal, but controls should be
  re-run whenever prompts, extraction, model, or context formatting changes.
- Deterministic tools dominate toolable tasks. Strategy and pattern gains should
  be judged separately on non-toolable and pattern-heavy subsets.
- Pattern discovery v1 is conservative and currently produces many
  `PatternFailure` artifacts. Artifact quality and candidate support are the
  next bottlenecks.
- SymPy equivalence checks do not prove arbitrary olympiad reasoning.
- Geometry and natural-language proof tasks remain weak without specialized
  diagrammatic or formal verification lanes.
- Runtime traces are evidence of graph decisions, not faithful model cognition.
- Local model names and prompt-following behavior vary across Ollama versions
  and quantizations.
