"""Тонкая абстракция векторного store. Сдача: FAISS. Qdrant/pgvector — stub."""

from __future__ import annotations

import logging
import os
import threading
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS

try:
    from langchain_huggingface import HuggingFaceEmbeddings
except ImportError:  # pragma: no cover
    from langchain_community.embeddings import HuggingFaceEmbeddings

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_FAISS_PATH = "index/faiss"
_FAISS_FILES = ("index.faiss", "index.pkl", "manifest.json")

log = logging.getLogger(__name__)

_embeddings: HuggingFaceEmbeddings | None = None
# path -> (store, fingerprint). Fingerprint = mtime_ns+size файлов на диске.
_faiss_cache: dict[str, tuple[FaissVectorStore, tuple]] = {}
_faiss_lock = threading.Lock()


def make_embeddings(model_name: str | None = None) -> HuggingFaceEmbeddings:
    global _embeddings
    name = model_name or DEFAULT_EMBEDDING_MODEL
    if _embeddings is None or getattr(_embeddings, "model_name", None) != name:
        _embeddings = HuggingFaceEmbeddings(model_name=name)
    return _embeddings


class VectorStore(ABC):
    @abstractmethod
    def similarity_search(self, query: str, k: int = 5) -> list[Document]:
        ...

    @abstractmethod
    def similarity_search_with_score(
        self, query: str, k: int = 5
    ) -> list[tuple[Document, float]]:
        ...


class FaissVectorStore(VectorStore):
    def __init__(self, store: FAISS) -> None:
        self._store = store

    def similarity_search(self, query: str, k: int = 5) -> list[Document]:
        return self._store.similarity_search(_as_text(query), k=k)

    def similarity_search_with_score(
        self, query: str, k: int = 5
    ) -> list[tuple[Document, float]]:
        text = _as_text(query)
        try:
            return self._store.similarity_search_with_score(text, k=k)
        except TypeError:
            # редкий сбой tokenizers на отдельных строках — повтор с ASCII-safe
            safe = text.encode("utf-8", "replace").decode("utf-8")
            return self._store.similarity_search_with_score(safe, k=k)

    def save(self, path: str) -> None:
        os.makedirs(path, exist_ok=True)
        self._store.save_local(path)

    @classmethod
    def from_documents(
        cls,
        documents: list[Document],
        embeddings: HuggingFaceEmbeddings | None = None,
    ) -> FaissVectorStore:
        emb = embeddings or make_embeddings()
        return cls(FAISS.from_documents(documents, emb))

    @classmethod
    def load(
        cls,
        path: str,
        embeddings: HuggingFaceEmbeddings | None = None,
    ) -> FaissVectorStore:
        emb = embeddings or make_embeddings()
        store = FAISS.load_local(
            path,
            emb,
            allow_dangerous_deserialization=True,  # свой index.pkl
        )
        return cls(store)


def _as_text(query: str) -> str:
    if query is None:
        return ""
    if not isinstance(query, str):
        query = str(query)
    return query.strip()


def _faiss_fingerprint(index_path: str) -> tuple:
    """Дешёвый снимок файлов индекса: смена после update_index.py видна по mtime/size."""
    root = Path(index_path)
    parts: list[tuple[str, int | None, int | None]] = []
    for name in _FAISS_FILES:
        try:
            st = (root / name).stat()
            parts.append((name, st.st_mtime_ns, st.st_size))
        except OSError:
            parts.append((name, None, None))
    return tuple(parts)


def _load_faiss_stable(index_path: str) -> tuple[FaissVectorStore, tuple]:
    """Читаем индекс; если файлы менялись во время load — пробуем ещё раз."""
    loaded: FaissVectorStore | None = None
    fp: tuple = ()
    for _ in range(3):
        fp_before = _faiss_fingerprint(index_path)
        loaded = FaissVectorStore.load(index_path)
        fp = _faiss_fingerprint(index_path)
        if fp_before == fp:
            return loaded, fp
    assert loaded is not None
    return loaded, fp


def load_vector_store(
    path: str | None = None,
    kind: str | None = None,
    **_: Any,
) -> VectorStore:
    """Фабрика. VECTOR_STORE=faiss сейчас; qdrant/pgvector — позже, не в сдаче."""
    store_kind = (kind or os.getenv("VECTOR_STORE", "faiss")).lower()
    index_path = path or os.getenv("FAISS_INDEX_PATH", DEFAULT_FAISS_PATH)

    if store_kind == "faiss":
        with _faiss_lock:
            fp = _faiss_fingerprint(index_path)
            cached = _faiss_cache.get(index_path)
            if cached is not None and cached[1] == fp:
                return cached[0]
            try:
                loaded, fp = _load_faiss_stable(index_path)
            except Exception:
                if cached is not None:
                    # rebuild ещё пишет файлы — отвечаем старым индексом, следующий запрос повторит
                    log.exception("FAISS reload failed, keep previous path=%s", index_path)
                    return cached[0]
                raise
            if cached is not None:
                log.info("FAISS index reloaded path=%s", index_path)
            _faiss_cache[index_path] = (loaded, fp)
            return loaded

    if store_kind in ("qdrant", "pgvector"):
        # Архитектурный задел: прод-стек не внедряем в сдачу.
        raise NotImplementedError(
            f"VECTOR_STORE={store_kind} не реализован в PoC; используйте faiss"
        )

    raise ValueError(f"Unknown VECTOR_STORE: {store_kind}")


def clear_vector_store_cache() -> None:
    """Сброс кэша после rebuild индекса в том же процессе."""
    with _faiss_lock:
        _faiss_cache.clear()
