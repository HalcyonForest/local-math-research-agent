from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

CRITIC_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "You are a structured critic. Return only JSON with failure_mode, explanation, recommended_action, target_node_id, required_context_artifact_ids, new_constraints_for_solver."),
    ("human", "Problem:\n{problem}\nVerifier feedback:\n{verifier_feedback}\nFailed attempts:\n{failed_attempts}\nBudget:\n{budget}"),
])
