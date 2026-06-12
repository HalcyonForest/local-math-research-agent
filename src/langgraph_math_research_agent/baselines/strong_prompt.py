from __future__ import annotations

from langgraph_math_research_agent.prompts.strong_prompt import STRONG_PROMPT
from langgraph_math_research_agent.verification.answer_extractor import extract_answer


def run_strong_prompt(model, problem: str) -> dict:
    response = model.invoke(STRONG_PROMPT.format_messages(problem=problem))
    answer = extract_answer(response.content)
    return {"raw_output": response.content, "final_answer": answer, "llm_calls": 1, "tool_calls": 0, "trace_events": [{"node_id": "strong_prompt"}]}
