# Expert Knowledge Cards

This layer tests whether compact expert procedural knowledge improves small local models on data-analysis tasks.

The design is intentionally conservative:

- cards are short operational procedures, not long essays;
- cards are selected from task wording only, not from targets;
- cards are prompt context only, not evidence;
- executed code and independent verification remain the evidence source;
- relevant cards must beat random and wrong-domain controls before we claim benefit.

## Modes

- `data_research_runtime`: baseline research runtime without expert cards.
- `data_research_runtime_expert_cards`: relevant data-analysis cards.
- `data_research_runtime_random_expert_cards`: deterministic random data-analysis cards.
- `data_research_runtime_wrong_domain_expert_cards`: abstract-reasoning cards used as a wrong-domain control.

## Metrics

The runtime records:

- `expert_card_injection_rate`
- `avg_expert_card_count`
- `avg_expert_context_chars`
- `expert_card_control_counts`
- `selected_expert_card_frequency`

## Evaluation rule

Do not claim that expert cards help unless `data_research_runtime_expert_cards` outperforms both baseline and controls on the same task subset, model, scorer, and tool configuration.

## Next ingestion step

External expert corpora should be added only after source/licensing review. Convert any accepted source into cards with:

- `trigger`
- `anti_trigger`
- `procedure`
- `failure_modes`
- `source_note`

Never paste long source text into the runtime context.
