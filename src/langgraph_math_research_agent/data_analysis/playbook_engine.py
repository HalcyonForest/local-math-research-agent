from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class PlaybookSpec:
    playbook_id: str
    title: str
    task_types: list[str]
    triggers: list[str]
    anti_triggers: list[str]
    obligations: list[str]
    verification_checks: list[str]
    repair_hints: list[str]
    source_note: str
    body: str = ""
    domain: str = "data_analysis"

    def to_dict(self) -> dict[str, Any]:
        return {
            "playbook_id": self.playbook_id,
            "title": self.title,
            "task_types": self.task_types,
            "triggers": self.triggers,
            "anti_triggers": self.anti_triggers,
            "obligations": self.obligations,
            "verification_checks": self.verification_checks,
            "repair_hints": self.repair_hints,
            "source_note": self.source_note,
            "domain": self.domain,
        }


@dataclass(frozen=True)
class TaskTypeReport:
    task_types: list[str]
    signals: dict[str, Any]
    confidence: float

    def to_dict(self) -> dict[str, Any]:
        return {"task_types": self.task_types, "signals": self.signals, "confidence": self.confidence}


@dataclass(frozen=True)
class PlaybookSelection:
    control: str
    playbooks: list[PlaybookSpec]
    scores: dict[str, float]
    reason: str
    task_type_report: TaskTypeReport

    @property
    def selected_playbook_ids(self) -> list[str]:
        return [playbook.playbook_id for playbook in self.playbooks]

    def to_dict(self) -> dict[str, Any]:
        return {
            "control": self.control,
            "playbooks": [playbook.to_dict() for playbook in self.playbooks],
            "selected_playbook_ids": self.selected_playbook_ids,
            "scores": self.scores,
            "reason": self.reason,
            "task_type_report": self.task_type_report.to_dict(),
        }


@dataclass(frozen=True)
class PlaybookObligationReport:
    passed: bool
    selected_playbook_ids: list[str]
    passed_obligations: list[str] = field(default_factory=list)
    failed_obligations: list[str] = field(default_factory=list)
    repair_hints: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "selected_playbook_ids": self.selected_playbook_ids,
            "passed_obligations": self.passed_obligations,
            "failed_obligations": self.failed_obligations,
            "repair_hints": self.repair_hints,
            "details": self.details,
        }


WRONG_DOMAIN_PLAYBOOKS = [
    PlaybookSpec(
        playbook_id="wrong_domain_proof_by_contradiction",
        title="Proof by Contradiction",
        task_types=["abstract_proof"],
        triggers=["prove", "contradiction"],
        anti_triggers=[],
        obligations=["Assume the conclusion is false and derive a contradiction."],
        verification_checks=["Check the contradiction follows from the assumptions."],
        repair_hints=["Rewrite the proof structure, not the data query."],
        source_note="wrong_domain_control",
        domain="math_reasoning",
    ),
    PlaybookSpec(
        playbook_id="wrong_domain_invariant_search",
        title="Invariant Search",
        task_types=["abstract_reasoning"],
        triggers=["invariant", "process"],
        anti_triggers=[],
        obligations=["Search for a quantity preserved by all allowed moves."],
        verification_checks=["Test the invariant on small cases."],
        repair_hints=["Construct a smaller invariant example."],
        source_note="wrong_domain_control",
        domain="math_reasoning",
    ),
]


def load_playbooks() -> list[PlaybookSpec]:
    playbook_dir = Path(__file__).resolve().parent / "playbooks"
    specs = [_parse_playbook(path) for path in sorted(playbook_dir.glob("*.md"))]
    return [spec for spec in specs if spec.playbook_id]


def classify_data_task(question: str, artifacts: list[dict[str, Any]] | None = None) -> TaskTypeReport:
    lower = question.strip().lower()
    signals = _schema_signals(artifacts or [])
    quoted_literals = re.findall(r"""["']([^"']+)["']""", question)
    signals["quoted_literals"] = quoted_literals

    task_types: list[str] = []
    if re.match(r"^(is|are|does|do|has|have|did|can|was|were)\b", lower) or any(
        phrase in lower for phrase in ("are there any", "is there any", "does any", "do any", "has any", "have any")
    ):
        task_types.append("boolean_existential")
    if re.search(r"\b(no|none|not|without)\b", lower):
        task_types.append("negated_boolean")
        if "boolean_existential" not in task_types:
            task_types.append("boolean_existential")
    if any(
        phrase in lower
        for phrase in (
            "above",
            "below",
            "greater than",
            "less than",
            "more than",
            "at least",
            "at most",
            "under",
            "over",
            "taller than",
            "younger than",
            "older than",
        )
    ):
        task_types.append("numeric_threshold")
    if any(word in lower for word in ("average", "mean", "rate", "percentage", "percent", "ratio")):
        task_types.append("mean_denominator")
    if any(word in lower for word in ("most", "least", "highest", "lowest", "largest", "smallest", "top", "bottom", "larger", "higher")):
        task_types.append("groupby_rank")
    if quoted_literals or any(
        word in lower
        for word in (
            "city",
            "country",
            "nationality",
            "borough",
            "category",
            "segment",
            "region",
            "type",
            "starts with",
            "contains",
        )
    ):
        task_types.append("categorical_filter")
    if any(word in lower for word in ("date", "day", "month", "year", "hour", "midnight", "noon", "time")):
        task_types.append("time_date_grounding")
    if _asks_for_scalar(lower):
        task_types.append("scalar_output")

    deduped = list(dict.fromkeys(task_types))
    confidence = min(1.0, 0.25 + 0.14 * len(deduped)) if deduped else 0.0
    return TaskTypeReport(task_types=deduped, signals=signals, confidence=round(confidence, 3))


def select_playbooks(
    question: str,
    artifacts: list[dict[str, Any]] | None = None,
    *,
    control: str = "relevant",
    max_playbooks: int = 2,
) -> PlaybookSelection:
    task_report = classify_data_task(question, artifacts)
    max_playbooks = max(0, max_playbooks)
    if max_playbooks == 0 or control == "none":
        return PlaybookSelection(control=control, playbooks=[], scores={}, reason="disabled", task_type_report=task_report)

    playbooks = load_playbooks()
    if control == "wrong_domain":
        selected = _deterministic_sample(WRONG_DOMAIN_PLAYBOOKS, question, max_playbooks)
        return PlaybookSelection(
            control=control,
            playbooks=selected,
            scores={playbook.playbook_id: 0.0 for playbook in selected},
            reason="deterministic_wrong_domain_control",
            task_type_report=task_report,
        )
    if control == "random":
        selected = _deterministic_sample(playbooks, question, max_playbooks)
        return PlaybookSelection(
            control=control,
            playbooks=selected,
            scores={playbook.playbook_id: 0.0 for playbook in selected},
            reason="deterministic_random_control",
            task_type_report=task_report,
        )
    if control != "relevant":
        raise ValueError(f"Unknown playbook control: {control}")

    scores = {playbook.playbook_id: _score_playbook(question, task_report, playbook) for playbook in playbooks}
    ranked = sorted(playbooks, key=lambda playbook: (-scores[playbook.playbook_id], playbook.playbook_id))
    selected = [playbook for playbook in ranked if scores[playbook.playbook_id] > 0][:max_playbooks]
    return PlaybookSelection(
        control=control,
        playbooks=selected,
        scores={playbook.playbook_id: scores[playbook.playbook_id] for playbook in selected},
        reason="matched_task_types_and_triggers" if selected else "no_relevant_playbook",
        task_type_report=task_report,
    )


def build_playbook_context(selection: PlaybookSelection | dict[str, Any], *, max_chars: int = 900) -> str:
    selection_dict = selection.to_dict() if isinstance(selection, PlaybookSelection) else selection
    playbooks = selection_dict.get("playbooks", [])
    if not playbooks:
        return ""
    sections = [
        "DATA ANALYSIS PLAYBOOKS",
        "Use these as procedural obligations only. They are not evidence.",
    ]
    for playbook in playbooks:
        obligations = "; ".join(str(item) for item in playbook.get("obligations", [])[:3])
        checks = "; ".join(str(item) for item in playbook.get("verification_checks", [])[:2])
        hints = "; ".join(str(item) for item in playbook.get("repair_hints", [])[:1])
        sections.append(f"- {playbook.get('playbook_id')}: {playbook.get('title')}")
        if obligations:
            sections.append(f"  Obligations: {obligations}")
        if checks:
            sections.append(f"  Verify: {checks}")
        if hints:
            sections.append(f"  Repair hint: {hints}")
    text = "\n".join(sections)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 34].rstrip() + "\n... [playbooks truncated]"


def evaluate_playbook_obligations(
    selection: PlaybookSelection | dict[str, Any],
    primary_code: str | None,
    verification_code: str | None,
    execution_result: dict[str, Any] | None,
) -> PlaybookObligationReport:
    selection_dict = selection.to_dict() if isinstance(selection, PlaybookSelection) else selection
    playbooks = selection_dict.get("playbooks", [])
    selected_ids = [str(playbook.get("playbook_id")) for playbook in playbooks]
    task_types = set(selection_dict.get("task_type_report", {}).get("task_types", []))
    task_types.update(str(item) for playbook in playbooks for item in playbook.get("task_types", []))
    primary = primary_code or ""
    verification = verification_code or ""
    execution = execution_result or {}
    answer = execution.get("answer")
    passed: list[str] = []
    failed: list[str] = []
    details: dict[str, Any] = {}

    def check(name: str, ok: bool, detail: Any | None = None) -> None:
        (passed if ok else failed).append(name)
        if detail is not None:
            details[name] = detail

    if not selected_ids:
        return PlaybookObligationReport(passed=True, selected_playbook_ids=[], details={"reason": "no_playbooks_selected"})

    if "boolean_existential" in task_types or "negated_boolean" in task_types:
        check("boolean_scalar_output", _is_boolean_text(answer), {"answer": answer})
        check("boolean_condition_in_code", _has_boolean_condition(primary), {"code_excerpt": primary[:240]})
    if "numeric_threshold" in task_types:
        check("numeric_threshold_filter", _has_numeric_threshold_expression(primary), {"code_excerpt": primary[:240]})
    if "mean_denominator" in task_types:
        check("mean_denominator_check", _has_mean_denominator_check(primary), {"code_excerpt": primary[:240]})
    if "groupby_rank" in task_types:
        check("groupby_rank_check", _has_groupby_rank_expression(primary), {"code_excerpt": primary[:240]})
    if "categorical_filter" in task_types:
        check("categorical_value_grounding", _has_categorical_grounding(primary), {"code_excerpt": primary[:240]})
    if "time_date_grounding" in task_types:
        check("time_date_grounding", _has_time_date_grounding(primary), {"code_excerpt": primary[:240]})
    if "scalar_output" in task_types:
        check("scalar_output", _is_scalar_like_answer(answer), {"answer": answer})
    if verification:
        check(
            "independent_verification_differs",
            not _copied_or_near_identical_code(primary, verification),
            {"primary_len": len(primary), "verification_len": len(verification)},
        )

    repair_hints = _repair_hints_for_failures(playbooks, failed)
    return PlaybookObligationReport(
        passed=not failed,
        selected_playbook_ids=selected_ids,
        passed_obligations=passed,
        failed_obligations=failed,
        repair_hints=repair_hints,
        details=details,
    )


def _parse_playbook(path: Path) -> PlaybookSpec:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError(f"Playbook missing YAML frontmatter: {path}")
    _, frontmatter, body = text.split("---", 2)
    data = yaml.safe_load(frontmatter) or {}
    return PlaybookSpec(
        playbook_id=str(data.get("playbook_id") or path.stem),
        title=str(data.get("title") or path.stem.replace("_", " ").title()),
        task_types=[str(item) for item in data.get("task_types", [])],
        triggers=[str(item) for item in data.get("triggers", [])],
        anti_triggers=[str(item) for item in data.get("anti_triggers", [])],
        obligations=[str(item) for item in data.get("obligations", [])],
        verification_checks=[str(item) for item in data.get("verification_checks", [])],
        repair_hints=[str(item) for item in data.get("repair_hints", [])],
        source_note=str(data.get("source_note") or "unspecified"),
        body=body.strip(),
    )


def _schema_signals(artifacts: list[dict[str, Any]]) -> dict[str, Any]:
    categorical_columns: list[str] = []
    numeric_columns: list[str] = []
    date_columns: list[str] = []
    categorical_examples: dict[str, list[str]] = {}
    for artifact in artifacts:
        if artifact.get("artifact_type") == "DatasetSchemaArtifact":
            dtypes = artifact.get("dtypes") or {}
            date_columns.extend(str(column) for column in artifact.get("date_columns", []))
            for column, dtype in dtypes.items():
                if dtype == "numeric":
                    numeric_columns.append(str(column))
                if dtype in {"categorical", "datetime_like"}:
                    categorical_columns.append(str(column))
        if artifact.get("artifact_type") == "ColumnStatsArtifact":
            for column, stats in (artifact.get("stats") or {}).items():
                if stats.get("type") == "numeric":
                    numeric_columns.append(str(column))
                if stats.get("type") == "categorical":
                    categorical_columns.append(str(column))
                    categorical_examples[str(column)] = [str(item) for item in stats.get("examples", [])]
    return {
        "categorical_columns": sorted(set(categorical_columns)),
        "numeric_columns": sorted(set(numeric_columns)),
        "date_columns": sorted(set(date_columns)),
        "categorical_examples": categorical_examples,
    }


def _asks_for_scalar(lower: str) -> bool:
    if any(phrase in lower for phrase in ("list all", "find all", "return all")):
        return False
    return bool(re.match(r"^(what|which|who|where|is|are|does|do|has|have|did|can|was|were|how many|how much)\b", lower))


def _score_playbook(question: str, task_report: TaskTypeReport, playbook: PlaybookSpec) -> float:
    lower = question.lower()
    if any(trigger.lower() in lower for trigger in playbook.anti_triggers):
        return -1.0
    score = 0.0
    overlap = set(task_report.task_types) & set(playbook.task_types)
    score += 3.0 * len(overlap)
    score += 0.5 * sum(1 for trigger in playbook.triggers if trigger.lower() in lower)
    if playbook.playbook_id == "scalar_output" and task_report.task_types:
        score = min(score + 0.25, 1.25)
    return score


def _deterministic_sample(items: list[PlaybookSpec], question: str, count: int) -> list[PlaybookSpec]:
    if count <= 0 or not items:
        return []
    digest = hashlib.sha256(question.encode("utf-8")).hexdigest()
    ranked = sorted(items, key=lambda item: hashlib.sha256(f"{digest}:{item.playbook_id}".encode("utf-8")).hexdigest())
    return ranked[:count]


def _is_boolean_text(answer: Any) -> bool:
    return str(answer).strip().lower() in {"true", "false", "yes", "no"}


def _is_scalar_like_answer(answer: Any) -> bool:
    if answer in {None, ""}:
        return False
    if isinstance(answer, (list, tuple, set, dict)):
        return False
    text = str(answer).strip()
    if not text or "\n" in text or len(text) > 300:
        return False
    if text.startswith("[") and text.endswith("]"):
        return False
    if text.startswith("{") and text.endswith("}"):
        return False
    return True


def _has_boolean_condition(code: str) -> bool:
    lower = code.lower()
    return any(token in lower for token in (".any(", ".all(", "len(", ".shape[0]", ".empty", "sum(", "==", "!=", ">", "<"))


def _has_numeric_threshold_expression(code: str) -> bool:
    return bool(re.search(r"(>=|<=|>|<)", code) and re.search(r"\d", code))


def _has_mean_denominator_check(code: str) -> bool:
    lower = code.lower()
    if "fillna(0" in lower or "fillna(0." in lower:
        return False
    has_mean = ".mean(" in lower or "average" in lower or "ratio" in lower or "/" in lower
    has_denominator = any(token in lower for token in ("len(", ".count(", ".notna(", ".dropna(", "denominator", "numerator", ".isna("))
    return has_mean and has_denominator


def _has_groupby_rank_expression(code: str) -> bool:
    lower = code.lower()
    return any(token in lower for token in ("groupby", "value_counts", "idxmax", "idxmin", "sort_values", "nlargest", "nsmallest"))


def _has_categorical_grounding(code: str) -> bool:
    lower = code.lower()
    string_literals = re.findall(r"""["']([^"'\n]{2,80})["']""", code)
    has_filter_literal = any("final answer" not in item.lower() and ".csv" not in item.lower() for item in string_literals)
    if not has_filter_literal:
        return True
    return any(token in lower for token in ("unique(", "value_counts(", ".str.lower(", ".str.casefold(", ".isin(", ".contains(", ".startswith("))


def _has_time_date_grounding(code: str) -> bool:
    lower = code.lower()
    return any(token in lower for token in ("to_datetime", ".dt.", "month", "year", "hour", "date", "time"))


def _copied_or_near_identical_code(primary: str, verification: str) -> bool:
    primary_norm = _normalize_code(primary)
    verification_norm = _normalize_code(verification)
    if not primary_norm or not verification_norm:
        return False
    if primary_norm == verification_norm:
        return True
    primary_tokens = set(primary_norm.split())
    verification_tokens = set(verification_norm.split())
    overlap = len(primary_tokens & verification_tokens) / max(1, len(primary_tokens | verification_tokens))
    return overlap >= 0.92


def _normalize_code(code: str) -> str:
    lines = []
    for line in code.lower().splitlines():
        stripped = re.sub(r"#.*", "", line).strip()
        if stripped:
            lines.append(re.sub(r"\s+", " ", stripped))
    return "\n".join(lines)


def _repair_hints_for_failures(playbooks: list[dict[str, Any]], failed: list[str]) -> list[str]:
    if not failed:
        return []
    hints: list[str] = []
    for playbook in playbooks:
        for hint in playbook.get("repair_hints", []):
            if hint not in hints:
                hints.append(str(hint))
    hints.extend(_specific_repair_hint(name) for name in failed if _specific_repair_hint(name))
    return list(dict.fromkeys(hints))


def _specific_repair_hint(failure: str) -> str:
    return {
        "boolean_scalar_output": "Return the truth value of the condition, not a row label or count.",
        "numeric_threshold_filter": "Rebuild the comparison from the question wording and the intended numeric column.",
        "mean_denominator_check": "Compute numerator/denominator or non-missing count explicitly before printing the mean/rate.",
        "categorical_value_grounding": "Inspect unique categorical values and normalize casing before filtering.",
        "independent_verification_differs": "Rewrite verification with a genuinely different pandas expression.",
    }.get(failure, "")
