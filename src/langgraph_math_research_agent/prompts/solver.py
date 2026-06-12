from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

SOLVER_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "You solve math tasks for an external verifier. Do not show reasoning, steps, markdown, bullets, or explanations. "
        "Return exactly one line in this format: Final answer: <answer>",
    ),
    ("human", "{context}"),
])
