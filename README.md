# AI Agent Abstract Research Harness

Я сделал этот проект вокруг одного практического вопроса из agent engineering:

> Когда маленькая локальная модель плохо решает сложные задачи, какие части
> агентного scaffold реально помогают, а какие просто выглядят умно в README?

Итог: локальный eval/runtime harness для проверки агентных scaffold-ов на
абстрактном reasoning и data-analysis задачах. Он гоняет Qwen-модели через
контролируемые benchmark lanes с Python, SymPy, pandas, routing, candidate
portfolios, beam candidates, verifier gates, evidence selection, run manifests,
traces и failure-mode reports.

Это не leaderboard-проект и не попытка заявить SOTA. Цель другая: сделать
поведение агента измеримым, воспроизводимым, проверяемым и трудным для
самообмана.

## История За 60 Секунд

Я начал с честных raw/strong-prompt baselines на маленькой локальной модели, а потом
построил runtime-слой, который превращает "модель дала ответ" в полноценное
аудируемое agent execution:

- routing между прямым ответом, tool-use и strategy context;
- генерация и запуск Python/SymPy/pandas кода;
- candidate memory и hypothesis ledger;
- independent verification;
- evidence-based answer selection;
- trace logging;
- controlled ablations;
- target-leak checks;
- отчеты по ошибкам и негативным экспериментам.

На MATH-style задачах Qwen3.5-4B дошел до 27.6% против 16.6% raw baseline и
15.8% strong-prompt baseline за счет Python/SymPy tools и adaptive routing. На
DataBench-style CSV задачах я построил data research runtime, который читает
schema/stats, пишет pandas-код, проверяет ответ независимым запросом, хранит
evidence, гоняет portfolio/beam candidates и аудирует ложное согласие между
несколькими candidate lanes.

Главный инженерный вывод: "добавить еще агентов" само по себе почти ничего не
значит. Нужны фиксированные subsets, run manifests, target-leak discipline,
trace inspection, stop rules и готовность честно выкидывать идеи, которые под
ablation не работают.

## Почему Это Agent Engineering, А Не Просто Python Вокруг Модели

Python/SymPy/pandas здесь являются execution substrate. Сам agent engineering
лежит уровнем выше:

- runtime решает, когда использовать tools, strategy context, portfolio или beam
  candidates;
- ответы модели превращаются в executable, scored, replayable artifacts;
- generation, verification и final selection разделены;
- несколько candidate lanes могут спорить или подтверждать друг друга;
- evidence selector выбирает не самый красивый текст, а наиболее поддержанный
  executed evidence answer;
- risk audit ловит ситуации, где "независимые" ветки согласились по одной и той
  же неправильной причине;
- каждый scaffold change сравнивается с baseline на одном и том же subset.

То есть проект не про то, что модель умеет вызвать Python. Проект про полный
quality loop вокруг агента: построить scaffold, прогнать ablation, посмотреть
traces, найти regressions, отвергнуть слабую идею и оставить воспроизводимый
результат.

## Headline Results

### MATH500 Ladder

Model: `qwen3.5:4b` via Ollama. Dataset size: 500 tasks.

| Stage | Mode | Accuracy | Correct | What changed |
|---|---|---:|---:|---|
| Raw model | `bare` | 16.6% | 83/500 | Minimal direct-answer baseline. |
| Strong prompt | `strong_prompt` | 15.8% | 79/500 | Stronger instruction alone did not help this local model. |
| + Python/SymPy tools | `full_tools_no_repair` | 24.2% | 121/500 | Deterministic execution produced the largest MATH gain. |
| + naive self-repair | `full_tools_direct_repair` | 20.2% | 101/500 | Repair without good gating hurt accuracy. |
| + adaptive routing | `adaptive_tools_or_minimal_strategy` | 27.6% | 138/500 | Best measured MATH mode: tools for toolable tasks, compact strategy context for the rest. |

### DataBench200 Ladder

Model: `qwen3.5:4b` via Ollama. Dataset: 200-task local DataBench CSV-QA subset.

| Stage | Mode | Accuracy | Correct | What changed |
|---|---|---:|---:|---|
| Raw model with data summary | `data_raw_with_data` | 0.0% | 0/200 | Question + schema/sample/stats, but no answer contract, tools, or scaffold. |
| Strong prompt with data summary | `data_strong_prompt` | 36.0% | 72/200 | Output contract and data-analysis framing. |
| + pandas execution | `data_python_tool` | 66.5% | 133/200 | One generated pandas script, executed locally. |
| + self-validation / research runtime | `data_research_runtime` | 72.5% | 145/200 | Schema artifacts, analysis plan, independent verification, repair, evidence selector. |
| + portfolio / beam candidates | `data_research_runtime_portfolio_v2_beam_v1` | 82.5% | 165/200 | Compiler diagnostics, semantic repair, portfolio arbitration, beam candidates. |
| + false-consensus audit | `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` | 83.0% | 166/200 | Current local champion; audits false `multi_support` and null-like agreement. |

DataBench audit added only +0.5pp on this 200-task subset. Не статистический breakthrough;
useful diagnostic case study: не продаю это как большой aggregate accuracy gain.
The stronger result is the full ladder: raw/unguided table reasoning was
essentially unusable, pandas execution made the system real, and portfolio/beam
selection added another large jump. The audit is valuable as a failure-analysis
case study: even "independent" candidate lanes can agree on the same wrong
grounding/query, so agreement quality must be inspected.

## Что Проект Показывает

- Benchmark-driven development вместо "мне кажется, prompt стал лучше".
- Local small-model setup, где слабый runtime design сразу виден.
- Python/SymPy/pandas tool execution с deterministic scoring.
- Target-leak-safe ablations и run manifests.
- Candidate memory, evidence tiers, verifier gates, portfolio selection и beam
  candidates.
- Trace-level observability: prediction, generated code, execution status,
  evidence basis, semantic risk flags, audit decisions и latency.
- Негативные результаты не спрятаны, а задокументированы как часть engineering
  loop.

В терминах интервью проект должен показать, что я умею не только "сделать
агента, который один раз что-то сделал", а провести весь цикл качества: выбрать
benchmark, построить runtime, измерить scaffold changes, найти failure modes,
объяснить regressions и упаковать результат так, чтобы другой инженер мог это
проверить.

Ключевые документы:

- [Results](docs/results.md)
- [Failure Modes](docs/failure_modes.md)
- [Reproducibility](docs/reproducibility.md)
- [Interview Story](docs/interview_story.md)
- [Architecture](docs/architecture.md)
- [Benchmark Decision Matrix](docs/benchmark_decision_matrix.md)

## Architecture

```mermaid
flowchart TD
  benchmark["Benchmark Runner<br/>dataset, split, manifest"] --> router["Runtime Router"]
  router --> tools["Tool Lanes<br/>Python/SymPy/Pandas"]
  router --> compiler["Compiler / Diagnostic Lane"]
  router --> beam["Portfolio / Beam Candidates"]
  tools --> evidence["Evidence Selector"]
  compiler --> evidence
  beam --> evidence
  evidence --> audit["Verifier + Risk Audit"]
  audit --> answer["Final Answer + Trace"]
  answer --> reports["Metrics / Reports / Failure Analysis"]
```

Ключевая идея архитектуры - разделение ответственности:

- модель предлагает reasoning или analysis code;
- tools выполняют проверяемые подшаги;
- runtime сохраняет candidates и evidence;
- selectors выбирают supported answer;
- audits помечают подозрительное согласие;
- reports уже post-hoc решают, помог scaffold или нет.

## Quick Start

Рекомендуется Python 3.11+.

```bash
git clone https://github.com/HalcyonForest/ai_agent_abstract_research_harness.git
cd ai_agent_abstract_research_harness

python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
```

Запуск тестов:

```bash
make test
```

Детерминированный smoke test:

```bash
make smoke
```

Сгенерировать static trace viewer по существующему DataBench dev250 champion
run:

```bash
make trace-viewer-dev250
```

HTML-отчет появится здесь:

```text
reports/databench_dev250_trace_viewer.html
```

## Local Model Setup

Установить Ollama и скачать локальную модель, на которой получены основные
результаты:

```bash
ollama pull qwen3.5:4b
ollama serve
```

Маленький MATH run:

```bash
.venv/bin/langgraph-math-agent ablate \
  --config configs/local_qwen35_4b_fast.yaml \
  --dataset data/math500.jsonl \
  --split dev_50 \
  --max-examples 50 \
  --modes strong_prompt,full_tools_no_repair,adaptive_tools_or_minimal_strategy \
  --output runs/qwen35_dev50_$(date +%Y%m%d_%H%M%S)
```

Маленький DataBench run:

```bash
make eval-databench-25
```

## Main Ablation Modes

MATH modes:

| Mode | Purpose |
|---|---|
| `strong_prompt` | Prompt-only baseline. |
| `full_tools_no_repair` | Python/SymPy execution без repair. |
| `strategy_paradigms_minimal` | Compact strategy-card context без tools. |
| `adaptive_tools_or_minimal_strategy` | Tools для toolable tasks, compact strategy context для остальных. |
| `pattern_runtime_only` | Pattern artifacts отдельно. |
| `adaptive_tools_or_strategy_or_pattern` | Tools + strategy/pattern routing. |

Data-analysis modes:

| Mode | Purpose |
|---|---|
| `data_raw_with_data` | Raw model sees schema/sample/stats, but gets no tools, answer contract, plan, validation, or research scaffold. |
| `data_strong_prompt` | Prompt-only table QA baseline. |
| `data_python_tool` | One-shot pandas code execution baseline. |
| `data_research_runtime` | Schema/stats artifacts, plan, code, independent verification, hypothesis ledger, evidence selector. |
| `data_research_runtime_portfolio_v2` | Добавляет guarded alternate candidates и portfolio arbitration. |
| `data_research_runtime_portfolio_v2_beam_v1` | Добавляет beam candidates с schema alias canonicalization. |
| `data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1` | Текущий локальный DataBench champion; аудирует false multi-support и null-like strong agreement. |

## Output Artifacts

Каждый ablation пишет:

```text
runs/<run_name>/
  run_manifest.json
  ablation_table.md
  ablation_table.csv
  report.md
  <mode>/
    predictions.jsonl
    traces.jsonl
    metrics.json
    summary.md
```

Важные поля: final answer, target answer, correctness, tool calls, generated
code, execution status, candidate evidence, selected evidence basis, evidence
tier, semantic risk flags, portfolio/beam/audit decisions и latency.

Сгенерировать comparison report из существующих dev250 predictions:

```bash
make compare-databench-dev250
```

Сгенерировать trace viewer напрямую:

```bash
.venv/bin/python scripts/render_data_trace_viewer.py \
  --predictions runs/databench_qwen35_dev250_multisupport_audit_v1_1_20260621_220642/data_research_runtime_portfolio_v2_beam_v1_multisupport_audit_v1_1/predictions.jsonl \
  --output reports/databench_dev250_trace_viewer.html \
  --max-rows 250
```

## Target-Leak Policy

Runtime не должен использовать dataset targets для solving, routing,
verification, repair, strategy selection, pattern discovery или finalization.

Targets разрешены только после execution для:

- post-hoc scoring;
- normalized target reporting;
- aggregate metrics;
- comparison reports;
- failure analysis.

Полезная статическая проверка:

```bash
rg -n "target_answer|normalized_target|canonical_target|oracle|score_prediction|verify_candidate\\(" \
  src/langgraph_math_research_agent/graph \
  src/langgraph_math_research_agent/memory \
  src/langgraph_math_research_agent/tools \
  src/langgraph_math_research_agent/patterns \
  src/langgraph_math_research_agent/data_analysis
```

## Что Не Сработало

Несколько правдоподобных scaffold-идей были протестированы и отклонены или
заморожены:

- широкий step-plan prompt injection ухудшил DataBench accuracy и latency;
- beam v4 на dev500 tied beam v1, но был медленнее;
- compiler-only оказался полезным для diagnostics, но unsafe как blind fallback;
- playbooks не побили random/wrong-domain controls на первом dev20 gate;
- длинный strategy/pattern context не побил compact adaptive routing на MATH.

Это не скрытые неудачи, а часть проекта. Harness нужен именно для того, чтобы
находить и отвергать слабые scaffold-идеи до того, как они превращаются в
публичные claims.

## Current Stop Rule

DataBench micro-optimization больше не является главной работой. Новый accuracy
module имеет смысл добавлять только если у него есть заранее объявленный failure
slice и одно из условий:

- +1.5pp to +2.0pp на большом same-subset comparison;
- минимум пять true fixes с низким или нулевым числом regressions в targeted
  slice;
- та же accuracy, но заметно ниже latency/tool calls;
- новый benchmark capability, который MATH/DataBench не тестируют.

## License

MIT.
