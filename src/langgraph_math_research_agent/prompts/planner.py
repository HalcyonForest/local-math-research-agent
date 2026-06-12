from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

PLANNER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "You are a planner for a math research LangGraph runtime. Return only JSON with a nodes array."),
    ("human", "Create a compact research plan for this problem:\n{problem}\nInclude dependencies, allowed tools, and expected artifact types."),
])
