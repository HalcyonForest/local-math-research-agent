from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class ModelResponse:
    content: str
    raw: object | None = None


class ChatModelAdapter(Protocol):
    model_name: str

    def invoke(self, prompt: str | list[dict]) -> ModelResponse:
        ...
