#!/usr/bin/env python3
"""Сборка FAISS-индекса по knowledge_base/ (Task3). Только embeddings, без LLM."""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag.vector_store import (
    DEFAULT_FAISS_PATH,
    FaissVectorStore,
    load_vector_store,
    make_embeddings,
)

KB_DIR = ROOT / "knowledge_base"
SMOKE_QUERIES = [
    "Что такое Аэромил и как его отпускать?",
    "Как оформить возврат рецептурного препарата?",
    "Что обычно покупают вместе с Аэромил?",
    "Какие правила доставки и часы работы сети?",
]


def extract_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("# "):
            return s[2:].strip()
    return fallback


def load_markdown_docs(kb_dir: Path) -> list[Document]:
    docs: list[Document] = []
    for path in sorted(kb_dir.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT).as_posix()
        title = extract_title(text, path.stem)
        docs.append(
            Document(
                page_content=text,
                metadata={"source": rel, "title": title},
            )
        )
    return docs


def chunk_documents(
    docs: list[Document],
    chunk_size: int,
    chunk_overlap: int,
) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    chunks: list[Document] = []
    for doc in docs:
        parts = splitter.split_documents([doc])
        stem = Path(doc.metadata["source"]).stem
        for i, part in enumerate(parts):
            meta = dict(part.metadata)
            meta["chunk_id"] = f"{stem}_{i:04d}"
            chunks.append(Document(page_content=part.page_content, metadata=meta))
    return chunks


def run_smoke(index_path: str, k: int) -> None:
    store = load_vector_store(path=index_path, kind="faiss")
    print("\n=== Smoke retrieval ===")
    for q in SMOKE_QUERIES:
        print(f"\nQ: {q}")
        hits = store.similarity_search_with_score(q, k=k)
        for rank, (doc, score) in enumerate(hits, 1):
            m = doc.metadata
            snippet = " ".join(doc.page_content.split())[:220]
            print(
                f"  {rank}. score={score:.4f} "
                f"source={m.get('source')} chunk_id={m.get('chunk_id')} "
                f"title={m.get('title')}\n     {snippet}..."
            )


def main() -> None:
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Build FAISS index (Task3)")
    parser.add_argument(
        "--out",
        default=os.getenv("FAISS_INDEX_PATH", DEFAULT_FAISS_PATH),
        help="Directory for FAISS.save_local",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=int(os.getenv("CHUNK_SIZE", "1000")),
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=int(os.getenv("CHUNK_OVERLAP", "150")),
    )
    parser.add_argument("--smoke", action="store_true", help="Run 3 sample queries")
    parser.add_argument("--top-k", type=int, default=int(os.getenv("TOP_K", "5")))
    args = parser.parse_args()

    t0 = time.perf_counter()
    docs = load_markdown_docs(KB_DIR)
    if not docs:
        raise SystemExit(f"No markdown docs in {KB_DIR}")

    chunks = chunk_documents(docs, args.chunk_size, args.chunk_overlap)
    embeddings = make_embeddings()
    store = FaissVectorStore.from_documents(chunks, embeddings)
    out_path = str(ROOT / args.out) if not os.path.isabs(args.out) else args.out
    store.save(out_path)
    elapsed = time.perf_counter() - t0

    print(f"documents={len(docs)}")
    print(f"chunks={len(chunks)}")
    print(f"elapsed_sec={elapsed:.1f}")
    print(f"index_path={out_path}")
    print(f"embedding_model=sentence-transformers/all-MiniLM-L6-v2 dim=384")

    if args.smoke:
        run_smoke(out_path, args.top_k)


if __name__ == "__main__":
    main()
