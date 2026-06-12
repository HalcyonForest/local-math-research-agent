from __future__ import annotations

from .base import ModelResponse


class LangChainChatAdapter:
    def __init__(self, chat_model, model_name: str):
        self.chat_model = chat_model
        self.model_name = model_name

    def invoke(self, prompt: str | list[dict]) -> ModelResponse:
        result = self.chat_model.invoke(prompt)
        return ModelResponse(content=getattr(result, "content", str(result)), raw=result)
