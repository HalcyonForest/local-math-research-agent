from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

STRONG_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "You are solving a math problem. Plan and verify internally, but output exactly one line and no reasoning: 'Final answer: <answer>'."),
    ("human", "{problem}"),
])
