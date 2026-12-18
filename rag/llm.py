"""Адаптер LLM_PROVIDER. Сдача: ollama. openai/yandex — stub (масштаб/VPC)."""

from __future__ import annotations

import os

from langchain_core.language_models.chat_models import BaseChatModel


def get_llm() -> BaseChatModel:
    provider = os.getenv("LLM_PROVIDER", "ollama").strip().lower()

    if provider == "ollama":
        from langchain_community.chat_models import ChatOllama

        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
            temperature=0.1,
        )

    if provider in ("openai", "yandex"):
        # Масштаб/VPC: в компании подключить SDK + ключи в секретнице; в PoC не тянем.
        raise NotImplementedError(
            f"LLM_PROVIDER={provider} не реализован в PoC; "
            "для сдачи используйте LLM_PROVIDER=ollama"
        )

    raise ValueError(f"Unknown LLM_PROVIDER: {provider}")
