from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class StepSpec:
    step_id: str
    objective: str
    required_evidence: list[str]
    required_operation: list[str]
    failure_if: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class StepPlan:
    artifact_id: str
    artifact_type: str
    steps: list[StepSpec]
    likely_operations: list[str]
    required_operations: list[str]
    warning: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "artifact_type": self.artifact_type,
            "steps": [step.to_dict() for step in self.steps],
            "likely_operations": self.likely_operations,
            "required_operations": self.required_operations,
            "warning": self.warning,
        }


def build_step_plan(
    question: str,
    artifacts: list[dict[str, Any]],
    grounding_probe: dict[str, Any],
) -> StepPlan:
    del question, artifacts
    likely_operations = list(grounding_probe.get("likely_operations", []))
    required_operations = list(grounding_probe.get("required_operations", []))
    steps = [
        StepSpec(
            step_id="ground_columns",
            objective="Select the exact CSV columns needed for the question.",
            required_evidence=["resolved column names copied from schema"],
            required_operation=[],
            failure_if=["selected column is absent from schema", "column choice ignores a higher-confidence probe match"],
        ),
        StepSpec(
            step_id="ground_values",
            objective="Resolve categorical/date/time/numeric values mentioned by the question.",
            required_evidence=["matched values or explicit absence from probe"],
            required_operation=[],
            failure_if=["filter value is not present and no absence claim is intended"],
        ),
        StepSpec(
            step_id="filter_rows",
            objective="Build only the filters explicitly requested by the question.",
            required_evidence=["filter row count and, when useful, sample matched rows"],
            required_operation=["boolean mask", "query", "loc"],
            failure_if=["filter row count is zero unexpectedly", "extra filter is not supported by the question"],
        ),
        StepSpec(
            step_id="aggregate_or_rank",
            objective="Compute the requested aggregate, count, rank, or boolean condition.",
            required_evidence=["operation used and intermediate shape/value"],
            required_operation=required_operations,
            failure_if=["required operation is missing", "aggregation denominator is wrong"],
        ),
        StepSpec(
            step_id="scalarize_answer",
            objective="Convert the result to the requested scalar answer type.",
            required_evidence=["single final answer value"],
            required_operation=[],
            failure_if=["answer is a row/list/table", "boolean question does not return True/False"],
        ),
        StepSpec(
            step_id="independent_check",
            objective="Recompute or sanity-check the answer with a different expression.",
            required_evidence=["independent count/aggregate/check result"],
            required_operation=[],
            failure_if=["independent check copies the same fragile expression"],
        ),
    ]
    return StepPlan(
        artifact_id="step_plan:deterministic",
        artifact_type="StepPlanArtifact",
        steps=steps,
        likely_operations=likely_operations,
        required_operations=required_operations,
        warning="This deterministic plan is target-free procedural guidance, not correctness evidence.",
    )


def build_step_plan_context(plan: StepPlan | dict[str, Any], max_chars: int = 900) -> str:
    data = plan.to_dict() if isinstance(plan, StepPlan) else plan
    if not data:
        return ""
    lines = [
        "STEP PLAN",
        "Follow these target-free steps and emit STEP_OUTPUTS_JSON before Final answer.",
        f"Likely operations: {data.get('likely_operations', [])}",
        f"Required operations: {data.get('required_operations', [])}",
    ]
    for step in data.get("steps", [])[:6]:
        lines.append(
            f"- {step.get('step_id')}: {step.get('objective')} | "
            f"required_op={step.get('required_operation', [])} | failure_if={step.get('failure_if', [])[:2]}"
        )
    lines.append(
        "Required stdout contract: print('STEP_OUTPUTS_JSON:', json.dumps(step_outputs, default=str)) "
        "then print('Final answer:', final_answer)."
    )
    text = "\n".join(lines)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 42].rstrip() + "\n... [step plan truncated]"


def step_plan_artifact(plan: StepPlan | dict[str, Any]) -> dict[str, Any]:
    data = plan.to_dict() if isinstance(plan, StepPlan) else plan
    return json.loads(json.dumps(data, default=str))
