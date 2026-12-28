"""Адаптер LLM_PROVIDER. Сдача: ollama. openai/yandex — stub (масштаб/VPC)."""

from __future__ import annotations

import os

from langchain_core.language_models.chat_models import BaseChatModel

_llm: BaseChatModel | None = None
_llm_key: str | None = None


def get_llm() -> BaseChatModel:
    global _llm, _llm_key
    provider = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
    model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
    base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    num_predict = int(os.getenv("OLLAMA_NUM_PREDICT", "256"))
    key = f"{provider}:{model}:{base}:np{num_predict}"

    if _llm is not None and _llm_key == key:
        return _llm

    if provider == "ollama":
        try:
            from langchain_ollama import ChatOllama
        except ImportError:  # pragma: no cover
            from langchain_community.chat_models import ChatOllama

        # num_predict режет «зацикленные» ответы (был кейс ~24k символов / ~400с)
        _llm = ChatOllama(
            model=model,
            base_url=base,
            temperature=0.1,
            num_predict=num_predict,
        )
        _llm_key = key
        return _llm

    if provider in ("openai", "yandex"):
        # Масштаб/VPC: в компании подключить SDK + ключи в секретнице; в PoC не тянем.
        raise NotImplementedError(
            f"LLM_PROVIDER={provider} не реализован в PoC; "
            "для сдачи используйте LLM_PROVIDER=ollama"
        )

    raise ValueError(f"Unknown LLM_PROVIDER: {provider}")
