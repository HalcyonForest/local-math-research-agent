from __future__ import annotations

import json
from pathlib import Path

from .base import ModelResponse


class FakeModelAdapter:
    """Deterministic scripted model used for tests and smoke runs."""

    def __init__(self, responses: list[str] | None = None, script_path: str | None = None):
        self.model_name = "scripted-fake"
        if responses is None and script_path:
            data = json.loads(Path(script_path).read_text(encoding="utf-8"))
            responses = list(data.get("default", []))
        self.responses = responses or []
        self.calls: list[str] = []
        self.index = 0

    def invoke(self, prompt: str | list[dict]) -> ModelResponse:
        prompt_text = prompt if isinstance(prompt, str) else "\n".join(str(m) for m in prompt)
        self.calls.append(prompt_text)
        lower = prompt_text.lower()
        if self.responses:
            content = self.responses[min(self.index, len(self.responses) - 1)]
            self.index += 1
            return ModelResponse(content=content)
        if "planner" in lower or "research plan" in lower:
            return ModelResponse(content=json.dumps(default_plan()))
        if "critic" in lower or "failure_mode" in lower:
            return ModelResponse(content=json.dumps({
                "failure_mode": "wrong_numeric_result",
                "explanation": "Verifier rejected the candidate.",
                "recommended_action": "request_new_candidate",
                "target_node_id": "generate_candidate_approaches",
                "required_context_artifact_ids": [],
                "new_constraints_for_solver": "Repair the arithmetic."
            }))
        if "what is the total revenue in orders.csv" in lower and "python_code" in lower:
            return ModelResponse(content=json.dumps({"python_code": "import pandas as pd\norders = pd.read_csv('orders.csv')\nprint('Final answer:', int(orders['revenue'].sum()))"}))
        if "which customer segment has the higher average spend" in lower and "python_code" in lower:
            return ModelResponse(content=json.dumps({"python_code": "import pandas as pd\ncustomers = pd.read_csv('customers.csv')\nanswer = customers.groupby('segment')['spend'].mean().idxmax()\nprint('Final answer:', answer)"}))
        if "which region has the larger number of customers" in lower and "python_code" in lower:
            return ModelResponse(content=json.dumps({"python_code": "import pandas as pd\ncustomers = pd.read_csv('customers.csv')\nanswer = customers.groupby('region').size().idxmax()\nprint('Final answer:', answer)"}))
        if "what is the total revenue in orders.csv" in lower:
            return ModelResponse(content="Final answer: 840")
        if "which customer segment has the higher average spend" in lower:
            return ModelResponse(content="Final answer: enterprise")
        if "which region has the larger number of customers" in lower:
            return ModelResponse(content="Final answer: EU")
        if "x^2 - 5*x + 6" in lower:
            return ModelResponse(content="Reasoning: The roots are 2 and 3.\nFinal answer: 2")
        return ModelResponse(content="Reasoning: direct arithmetic.\nFinal answer: 4")


def default_plan() -> dict:
    return {
        "nodes": [
            {"node_id": "parse_problem", "title": "Parse", "objective": "Parse the problem", "dependencies": [], "expected_artifact_type": "ProblemParse", "allowed_tools": [], "max_llm_calls": 1, "max_tool_calls": 0},
            {"node_id": "generate_candidate_approaches", "title": "Solve", "objective": "Find a candidate answer", "dependencies": ["parse_problem"], "expected_artifact_type": "CandidateAnswer", "allowed_tools": ["python", "sympy"], "max_llm_calls": 2, "max_tool_calls": 2},
            {"node_id": "verify_candidate", "title": "Verify", "objective": "Verify the candidate", "dependencies": ["generate_candidate_approaches"], "expected_artifact_type": "VerificationResult", "allowed_tools": ["sympy"], "max_llm_calls": 1, "max_tool_calls": 2},
            {"node_id": "finalize_answer", "title": "Finalize", "objective": "Return the final answer", "dependencies": ["verify_candidate"], "expected_artifact_type": "FinalAnswer", "allowed_tools": [], "max_llm_calls": 1, "max_tool_calls": 0},
        ]
    }
