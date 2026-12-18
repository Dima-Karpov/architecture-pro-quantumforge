"""RAG: query → retrieve FAISS → prompt (few-shot + CoT) → LLM → ответ."""

from __future__ import annotations

import os
from dataclasses import dataclass

from langchain_core.documents import Document

from rag.llm import get_llm
from rag.prompts import build_messages
from rag.vector_store import load_vector_store

DONT_KNOW = "Я не знаю"


@dataclass
class RagResult:
    answer: str
    docs: list[Document]
    scores: list[float]


def _top_k() -> int:
    return int(os.getenv("TOP_K", "5"))


def _score_threshold() -> float | None:
    raw = os.getenv("SCORE_THRESHOLD", "").strip()
    if not raw:
        return None
    return float(raw)


def retrieve(query: str, k: int | None = None) -> list[tuple[Document, float]]:
    store = load_vector_store()
    return store.similarity_search_with_score(query, k=k or _top_k())


def ask(query: str) -> str:
    """Полный цикл RAG. Возвращает текст ответа для пользователя."""
    return ask_detailed(query).answer


def ask_detailed(query: str) -> RagResult:
    hits = retrieve(query)
    threshold = _score_threshold()

    if not hits:
        return RagResult(answer=DONT_KNOW, docs=[], scores=[])

    # FAISS L2: меньше = ближе. Порог отсекает «далёкие» хиты.
    if threshold is not None and all(score > threshold for _, score in hits):
        return RagResult(
            answer=DONT_KNOW,
            docs=[d for d, _ in hits],
            scores=[s for _, s in hits],
        )

    docs = [d for d, _ in hits]
    scores = [s for _, s in hits]
    llm = get_llm()
    messages = build_messages(query, docs)
    response = llm.invoke(messages)
    text = getattr(response, "content", None) or str(response)
    return RagResult(answer=str(text).strip(), docs=docs, scores=scores)
