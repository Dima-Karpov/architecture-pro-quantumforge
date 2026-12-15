"""Тонкая абстракция векторного store. Сдача: FAISS. Qdrant/pgvector — stub."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_FAISS_PATH = "index/faiss"


def make_embeddings(model_name: str | None = None) -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
        model_name=model_name or DEFAULT_EMBEDDING_MODEL,
    )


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
        return self._store.similarity_search(query, k=k)

    def similarity_search_with_score(
        self, query: str, k: int = 5
    ) -> list[tuple[Document, float]]:
        return self._store.similarity_search_with_score(query, k=k)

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


def load_vector_store(
    path: str | None = None,
    kind: str | None = None,
    **_: Any,
) -> VectorStore:
    """Фабрика. VECTOR_STORE=faiss сейчас; qdrant/pgvector — позже, не в сдаче."""
    store_kind = (kind or os.getenv("VECTOR_STORE", "faiss")).lower()
    index_path = path or os.getenv("FAISS_INDEX_PATH", DEFAULT_FAISS_PATH)

    if store_kind == "faiss":
        return FaissVectorStore.load(index_path)

    if store_kind in ("qdrant", "pgvector"):
        # Архитектурный задел: прод-стек не внедряем в сдачу.
        raise NotImplementedError(
            f"VECTOR_STORE={store_kind} не реализован в PoC; используйте faiss"
        )

    raise ValueError(f"Unknown VECTOR_STORE: {store_kind}")
