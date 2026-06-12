from __future__ import annotations

from langgraph_math_research_agent.prompts.strong_prompt import STRONG_PROMPT
from langgraph_math_research_agent.tools.math_tool_planner import execute_math_tool_plan
from langgraph_math_research_agent.verification.answer_extractor import extract_answer


def run_python_tool_baseline(model, problem: str) -> dict:
    tool_calls = []
    tool_hint = ""
    tool_result = execute_math_tool_plan(problem)
    if tool_result.get("status") == "ok":
        tool_calls.append({"tool": tool_result.get("tool", "math_tool_planner"), "result": tool_result})
        tool_hint = (
            "\nDeterministic Python/SymPy tool result: "
            f"answer={tool_result.get('answer')}; explanation={tool_result.get('explanation')}. "
            "Use this result if it directly answers the problem."
        )
    response = model.invoke(STRONG_PROMPT.format_messages(problem=problem + tool_hint))
    answer = extract_answer(response.content)
    if tool_result.get("status") == "ok" and float(tool_result.get("confidence", 0.0)) >= 0.9:
        answer = str(tool_result.get("answer"))
    elif answer is None and tool_result.get("status") == "ok":
        answer = str(tool_result.get("answer"))
    return {"raw_output": response.content, "final_answer": answer, "llm_calls": 1, "tool_calls": len(tool_calls), "tool_call_records": tool_calls, "trace_events": [{"node_id": "python_tool_baseline"}]}
