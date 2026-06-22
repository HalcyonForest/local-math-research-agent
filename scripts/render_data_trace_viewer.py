#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a static HTML viewer for data-analysis predictions.")
    parser.add_argument("--predictions", required=True, help="Path to predictions.jsonl.")
    parser.add_argument("--output", required=True, help="Output HTML path.")
    parser.add_argument("--max-rows", type=int, default=250)
    args = parser.parse_args()

    rows = load_predictions(Path(args.predictions).expanduser(), max_rows=args.max_rows)
    html_text = render_trace_viewer(rows, title=Path(args.predictions).parent.name)
    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html_text, encoding="utf-8")
    print(f"wrote {output.resolve()} ({len(rows)} rows)")
    return 0


def load_predictions(path: Path, max_rows: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            rows.append(json.loads(line))
            if len(rows) >= max_rows:
                break
    return rows


def render_trace_viewer(rows: list[dict[str, Any]], title: str = "data trace viewer") -> str:
    cards = "\n".join(_render_card(row, index) for index, row in enumerate(rows, start=1))
    correct = sum(1 for row in rows if bool(row.get("is_correct")))
    wrong = len(rows) - correct
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_esc(title)} - Data Trace Viewer</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f6f7f9;
      --panel: #ffffff;
      --ink: #17202a;
      --muted: #637083;
      --line: #d9dee7;
      --good: #0f766e;
      --bad: #b42318;
      --chip: #edf2f7;
      --warn: #8a5a00;
    }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--ink);
    }}
    header {{
      padding: 24px;
      border-bottom: 1px solid var(--line);
      background: var(--panel);
      position: sticky;
      top: 0;
      z-index: 2;
    }}
    h1 {{ margin: 0 0 8px; font-size: 24px; }}
    .summary {{ color: var(--muted); margin-bottom: 16px; }}
    .controls {{ display: flex; gap: 10px; flex-wrap: wrap; }}
    input, select {{
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 8px 10px;
      font-size: 14px;
      background: #fff;
    }}
    main {{ padding: 18px 24px 40px; }}
    article {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
      margin-bottom: 12px;
    }}
    article.correct {{ border-left: 5px solid var(--good); }}
    article.wrong {{ border-left: 5px solid var(--bad); }}
    .topline {{
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: baseline;
      margin-bottom: 10px;
    }}
    .task {{ font-weight: 700; }}
    .status.correct {{ color: var(--good); font-weight: 700; }}
    .status.wrong {{ color: var(--bad); font-weight: 700; }}
    .question {{ font-size: 16px; margin: 8px 0 12px; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 10px;
    }}
    .field {{
      border-top: 1px solid var(--line);
      padding-top: 8px;
      min-width: 0;
    }}
    .label {{
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      margin-bottom: 4px;
    }}
    .value {{
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 13px;
    }}
    .chips {{ display: flex; gap: 6px; flex-wrap: wrap; }}
    .chip {{
      background: var(--chip);
      border-radius: 999px;
      padding: 3px 8px;
      font-size: 12px;
    }}
    .chip.warn {{ color: var(--warn); }}
    details {{
      margin-top: 10px;
      border-top: 1px solid var(--line);
      padding-top: 10px;
    }}
    summary {{ cursor: pointer; color: var(--muted); }}
    pre {{
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      background: #f2f4f7;
      border-radius: 6px;
      padding: 10px;
      font-size: 12px;
    }}
  </style>
</head>
<body>
  <header>
    <h1>Data Trace Viewer</h1>
    <div class="summary">{_esc(title)} - {len(rows)} rows, {correct} correct, {wrong} wrong</div>
    <div class="controls">
      <input id="search" placeholder="Search task, question, answer, flags" oninput="filterCards()">
      <select id="status" onchange="filterCards()">
        <option value="all">all statuses</option>
        <option value="correct">correct</option>
        <option value="wrong">wrong</option>
      </select>
    </div>
  </header>
  <main id="cards">
    {cards}
  </main>
  <script>
    function filterCards() {{
      const query = document.getElementById('search').value.toLowerCase();
      const status = document.getElementById('status').value;
      document.querySelectorAll('article').forEach(card => {{
        const text = card.dataset.search;
        const statusOk = status === 'all' || card.dataset.status === status;
        const queryOk = !query || text.includes(query);
        card.style.display = statusOk && queryOk ? '' : 'none';
      }});
    }}
  </script>
</body>
</html>
"""


def _render_card(row: dict[str, Any], index: int) -> str:
    status = "correct" if bool(row.get("is_correct")) else "wrong"
    task_id = str(row.get("problem_id") or row.get("task_id") or f"row_{index}")
    question = str(row.get("question") or "")
    answer = _stringify(row.get("final_answer"))
    target = _stringify(row.get("target_answer") or row.get("target"))
    basis = _stringify(row.get("evidence_selection_basis") or row.get("portfolio_selection", {}).get("selection_basis"))
    tier = _stringify(row.get("evidence_tier"))
    latency = _stringify(row.get("latency_sec"))
    code_status = _stringify(row.get("code_execution_status") or row.get("execution_result", {}).get("status"))
    semantic_flags = _listify(row.get("semantic_risk_flags"))
    audit_flags = _listify(row.get("multisupport_audit_flags"))
    beam_reason = _stringify(row.get("beam_selection_basis") or row.get("beam_reason"))
    portfolio_source = _stringify(row.get("portfolio_selected_source"))
    audit_source = _stringify(row.get("multisupport_selected_source"))
    search_blob = " ".join(
        [
            task_id,
            question,
            answer,
            target,
            basis,
            tier,
            " ".join(semantic_flags),
            " ".join(audit_flags),
            beam_reason,
            portfolio_source,
            audit_source,
        ]
    ).lower()
    return f"""
    <article class="{status}" data-status="{status}" data-search="{_attr(search_blob)}">
      <div class="topline">
        <div class="task">{index}. {_esc(task_id)}</div>
        <div class="status {status}">{status}</div>
      </div>
      <div class="question">{_esc(question)}</div>
      <div class="grid">
        {_field("Prediction", answer)}
        {_field("Target", target)}
        {_field("Evidence basis", basis)}
        {_field("Evidence tier", tier)}
        {_field("Portfolio source", portfolio_source)}
        {_field("Beam basis", beam_reason)}
        {_field("Audit source", audit_source)}
        {_field("Code status", code_status)}
        {_field("Latency sec", latency)}
      </div>
      {_chips("Semantic risks", semantic_flags)}
      {_chips("Audit flags", audit_flags)}
      <details>
        <summary>Raw selected fields</summary>
        <pre>{_esc(json.dumps(_compact_raw(row), indent=2, ensure_ascii=False, default=str))}</pre>
      </details>
    </article>
    """


def _field(label: str, value: str) -> str:
    return f"""<div class="field"><div class="label">{_esc(label)}</div><div class="value">{_esc(value)}</div></div>"""


def _chips(label: str, values: list[str]) -> str:
    if not values:
        return ""
    chips = "".join(f'<span class="chip warn">{_esc(value)}</span>' for value in values)
    return f'<div class="field"><div class="label">{_esc(label)}</div><div class="chips">{chips}</div></div>'


def _compact_raw(row: dict[str, Any]) -> dict[str, Any]:
    keys = [
        "problem_id",
        "mode",
        "is_correct",
        "final_answer",
        "target_answer",
        "evidence_selection_basis",
        "evidence_tier",
        "semantic_risk_flags",
        "portfolio_selection",
        "beam_selected",
        "beam_selection_basis",
        "multisupport_audit_report",
        "multisupport_audit_selection",
        "execution_result",
        "verification_result",
        "latency_sec",
    ]
    return {key: row.get(key) for key in keys if key in row}


def _listify(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if str(item)]
    return [str(value)] if str(value) else []


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return str(value)


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=False)


def _attr(value: Any) -> str:
    return html.escape(str(value), quote=True)


if __name__ == "__main__":
    raise SystemExit(main())
