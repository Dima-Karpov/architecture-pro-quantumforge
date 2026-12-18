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

from rag.indexing import KB_DIR, chunk_documents, load_markdown_docs, write_index_manifest
from rag.vector_store import (
    DEFAULT_EMBEDDING_MODEL,
    DEFAULT_FAISS_PATH,
    FaissVectorStore,
    load_vector_store,
    make_embeddings,
)

SMOKE_QUERIES = [
    "Что такое Аэромил и как его отпускать?",
    "Как оформить возврат рецептурного препарата?",
    "Что обычно покупают вместе с Аэромил?",
    "Какие правила доставки и часы работы сети?",
]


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
    manifest = write_index_manifest(
        Path(out_path),
        kb_dir=KB_DIR,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        embedding_model=DEFAULT_EMBEDDING_MODEL,
        chunks_total=len(chunks),
    )
    elapsed = time.perf_counter() - t0

    print(f"documents={len(docs)}")
    print(f"chunks={len(chunks)}")
    print(f"elapsed_sec={elapsed:.1f}")
    print(f"index_path={out_path}")
    print(f"manifest={manifest}")
    print(f"embedding_model={DEFAULT_EMBEDDING_MODEL} dim=384")

    if args.smoke:
        run_smoke(out_path, args.top_k)


if __name__ == "__main__":
    main()
