from __future__ import annotations

from langgraph_math_research_agent.config import HarnessConfig

from .fake import FakeModelAdapter


def create_model(cfg: HarnessConfig):
    if cfg.model_backend == "fake":
        return FakeModelAdapter()
    if cfg.model_backend == "openai_compatible":
        from .openai_compatible import create_openai_compatible_model

        return create_openai_compatible_model(
            cfg.model_name,
            cfg.base_url or "http://localhost:11434/v1",
            cfg.api_key or "ollama",
            cfg.temperature,
            cfg.max_tokens,
        )
    if cfg.model_backend == "ollama":
        from .ollama import create_ollama_model

        return create_ollama_model(cfg.model_name, cfg.temperature, cfg.max_tokens)
    raise ValueError(f"Unsupported model_backend: {cfg.model_backend}")
