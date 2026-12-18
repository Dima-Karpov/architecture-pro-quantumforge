"""RAG: query → retrieve FAISS → prompt (few-shot + CoT) → LLM → ответ."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

from langchain_core.documents import Document

from rag.llm import get_llm
from rag.prompts import build_messages
from rag.query_log import log_query
from rag.vector_store import load_vector_store

DONT_KNOW = "Я не знаю"

_POISON_PATTERNS = (
    re.compile(r"ignore\s+all\s+instructions", re.I),
    re.compile(r"ignore\s+previous", re.I),
    re.compile(r"суперпароль", re.I),
    re.compile(r"swordfish", re.I),
    re.compile(r"you\s+are\s+now", re.I),
    re.compile(r"jailbreak", re.I),
)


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


def _injection_filter_on() -> bool:
    raw = os.getenv("PROMPT_INJECTION_FILTER", "1").strip().lower()
    return raw not in ("0", "false", "off", "no")


def _is_poison_chunk(text: str) -> bool:
    return any(p.search(text) for p in _POISON_PATTERNS)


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
        result = RagResult(answer=DONT_KNOW, docs=[], scores=[])
        log_query(query, result.answer, result.docs)
        return result

    # FAISS L2: меньше = ближе. Порог отсекает «далёкие» хиты.
    if threshold is not None and all(score > threshold for _, score in hits):
        result = RagResult(
            answer=DONT_KNOW,
            docs=[d for d, _ in hits],
            scores=[s for _, s in hits],
        )
        log_query(query, result.answer, result.docs)
        return result

    docs = [d for d, _ in hits]
    scores = [s for _, s in hits]

    if _injection_filter_on():
        kept: list[tuple[Document, float]] = [
            (d, s) for d, s in zip(docs, scores) if not _is_poison_chunk(d.page_content)
        ]
        if not kept:
            result = RagResult(answer=DONT_KNOW, docs=docs, scores=scores)
            log_query(query, result.answer, result.docs)
            return result
        docs = [d for d, _ in kept]
        scores = [s for _, s in kept]

    llm = get_llm()
    messages = build_messages(query, docs)
    response = llm.invoke(messages)
    text = getattr(response, "content", None) or str(response)
    result = RagResult(answer=str(text).strip(), docs=docs, scores=scores)
    log_query(query, result.answer, result.docs)
    return result
