from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

BARE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "Answer the math problem. Output exactly one line and no reasoning: 'Final answer: <answer>'."),
    ("human", "{problem}"),
])
