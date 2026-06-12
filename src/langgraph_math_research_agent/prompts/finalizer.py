from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

FINALIZER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "Finalize a verified math answer. Keep reasoning summary short and do not invent new claims."),
    ("human", "Problem: {problem}\nCandidate: {candidate}\nVerifier results: {verifier_results}\nReturn Final answer: <answer> and a one-sentence summary."),
])
