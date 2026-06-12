from __future__ import annotations

from langchain_openai import ChatOpenAI

from .langchain_chat import LangChainChatAdapter


def create_openai_compatible_model(model_name: str, base_url: str, api_key: str, temperature: float, max_tokens: int):
    return LangChainChatAdapter(
        ChatOpenAI(model=model_name, base_url=base_url, api_key=api_key, temperature=temperature, max_tokens=max_tokens),
        model_name=model_name,
    )
