from __future__ import annotations

from langchain_ollama import ChatOllama

from .langchain_chat import LangChainChatAdapter


def create_ollama_model(model_name: str, temperature: float, max_tokens: int):
    return LangChainChatAdapter(
        ChatOllama(model=model_name, temperature=temperature, num_predict=max_tokens, reasoning=False),
        model_name=model_name,
    )
