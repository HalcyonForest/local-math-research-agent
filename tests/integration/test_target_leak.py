from __future__ import annotations

import json

from langgraph_math_research_agent.config import HarnessConfig
from langgraph_math_research_agent.evaluation.ablations import run_mode
from langgraph_math_research_agent.graph.build_graph import build_graph
from langgraph_math_research_agent.graph.state import make_initial_state
from langgraph_math_research_agent.models.fake import FakeModelAdapter, default_plan


POISON_TARGET = "999999"


def test_graph_runtime_does_not_prompt_with_target_answer():
    responses = [
        json.dumps(default_plan()),
        "Reasoning: first try.\nFinal answer: 5",
        "Reasoning: repaired without oracle.\nFinal answer: 4",
    ]
    model = FakeModelAdapter(responses=responses)
    cfg = HarnessConfig(
        enable_deterministic_tools=False,
        max_critic_calls_per_problem=0,
        max_repair_attempts_per_problem=1,
    )
    graph = build_graph(model, cfg)
    state = make_initial_state(
        run_id="r",
        problem_id="poison",
        problem="Compute 2 + 2.",
        target_answer=POISON_TARGET,
        max_solver_calls=2,
        max_critic_calls=0,
        max_repair_attempts=1,
        max_tool_calls=0,
    )

    final = graph.invoke(state, config={"recursion_limit": 50})

    assert final["final_answer"] == "4"
    assert final["is_correct"] is None
    assert all(POISON_TARGET not in prompt for prompt in model.calls)
    assert POISON_TARGET not in str(final.get("current_prompt_summary", ""))
    assert POISON_TARGET not in json.dumps(final.get("candidate_selection", {}), default=str)
    assert _details_do_not_contain_oracle_fields(final.get("verifier_results", []))


def test_ablation_runner_attaches_target_only_after_graph_invoke(tmp_path):
    dataset = tmp_path / "poison.jsonl"
    dataset.write_text(
        json.dumps({
            "id": "poison-1",
            "problem": "Compute 2 + 2.",
            "target": POISON_TARGET,
            "subject": "Arithmetic",
            "difficulty": "easy",
            "source": "canary",
        }) + "\n",
        encoding="utf-8",
    )
    responses = [
        json.dumps(default_plan()),
        "Reasoning: first try.\nFinal answer: 5",
        "Reasoning: repaired without oracle.\nFinal answer: 4",
    ]
    model = FakeModelAdapter(responses=responses)
    cfg = HarnessConfig(
        dataset_path=str(dataset),
        max_examples=1,
        enable_deterministic_tools=False,
        max_critic_calls_per_problem=0,
        max_repair_attempts_per_problem=1,
        output_dir=str(tmp_path / "run"),
    )

    metrics = run_mode("full_tools_direct_repair", model, cfg, tmp_path / "run")
    prediction = json.loads((tmp_path / "run" / "full_tools_direct_repair" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])

    assert metrics["accuracy"] == 0.0
    assert prediction["target_answer"] == POISON_TARGET
    assert prediction["final_answer"] == "4"
    assert prediction["is_correct"] is False
    assert prediction["runtime_is_verified"] is False
    assert all(POISON_TARGET not in prompt for prompt in model.calls)
    assert _details_do_not_contain_oracle_fields(prediction["runtime_verifier_results"])
    assert POISON_TARGET not in json.dumps(prediction.get("candidate_selection", {}), default=str)
    assert any(
        result.get("details", {}).get("target") == POISON_TARGET
        for result in prediction["oracle_verifier_results"]
        if isinstance(result.get("details"), dict)
    )


def _details_do_not_contain_oracle_fields(results: list[dict]) -> bool:
    forbidden = {"target", "target_answer", "canonical_target", "normalized_target", "scoring"}
    for result in results:
        details = result.get("details")
        if isinstance(details, dict) and any(key in details for key in forbidden):
            return False
    return True
