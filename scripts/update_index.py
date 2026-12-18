#!/usr/bin/env python3
"""Ежедневное обновление FAISS по knowledge_base/ (Task6). sha256 → rebuild-on-change."""

from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

from rag.indexing import (
    KB_DIR,
    MANIFEST_NAME,
    chunk_documents,
    index_size_bytes,
    load_markdown_docs,
    scan_kb_files,
    write_index_manifest,
)
from rag.vector_store import (
    DEFAULT_EMBEDDING_MODEL,
    DEFAULT_FAISS_PATH,
    FaissVectorStore,
    make_embeddings,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _log(path: Path, line: str) -> None:
    print(line)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_manifest(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def diff_files(
    current: dict[str, dict[str, Any]],
    previous: dict[str, dict[str, Any]] | None,
) -> tuple[list[str], list[str], list[str]]:
    """Дельта по содержимому (sha256). mtime в manifest только для ops, не триггерит rebuild."""
    prev = previous or {}
    added = sorted(set(current) - set(prev))
    deleted = sorted(set(prev) - set(current))
    changed = sorted(
        rel
        for rel in set(current) & set(prev)
        if current[rel]["sha256"] != prev[rel].get("sha256")
    )
    return added, changed, deleted


def rebuild(
    kb_dir: Path,
    out_dir: Path,
    chunk_size: int,
    chunk_overlap: int,
) -> int:
    docs = load_markdown_docs(kb_dir)
    if not docs:
        raise RuntimeError(f"No markdown docs in {kb_dir}")
    chunks = chunk_documents(docs, chunk_size, chunk_overlap)
    embeddings = make_embeddings()
    store = FaissVectorStore.from_documents(chunks, embeddings)
    store.save(str(out_dir))
    return len(chunks)


def main() -> int:
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(
        description="Update FAISS index when knowledge_base/ changes (Task6)"
    )
    parser.add_argument(
        "--kb",
        default=str(KB_DIR),
        help="Knowledge base directory",
    )
    parser.add_argument(
        "--out",
        default=os.getenv("FAISS_INDEX_PATH", DEFAULT_FAISS_PATH),
        help="FAISS index directory",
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
    parser.add_argument(
        "--log",
        default="logs/update_index.log",
        help="Append-only log file",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Rebuild even if manifest matches",
    )
    args = parser.parse_args()

    kb_dir = Path(args.kb)
    if not kb_dir.is_absolute():
        kb_dir = ROOT / kb_dir
    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    log_path = Path(args.log)
    if not log_path.is_absolute():
        log_path = ROOT / log_path
    manifest_path = out_dir / MANIFEST_NAME

    started = _utc_now()
    _log(log_path, f"[{started}] start update_index kb={kb_dir} out={out_dir}")

    try:
        current = scan_kb_files(kb_dir, ROOT)
        old = load_manifest(manifest_path)
        old_files = (old or {}).get("files") if old else None
        if not isinstance(old_files, dict):
            old_files = None

        params_changed = False
        if old:
            params_changed = (
                old.get("chunk_size") != args.chunk_size
                or old.get("chunk_overlap") != args.chunk_overlap
                or old.get("embedding_model") != DEFAULT_EMBEDDING_MODEL
            )

        added, changed, deleted = diff_files(current, old_files)
        need_rebuild = (
            args.force
            or old is None
            or params_changed
            or bool(added or changed or deleted)
        )

        if not need_rebuild:
            ended = _utc_now()
            day = ended[:10]
            summary = (
                f"index updated at {day}, 0 files added, 0 errors "
                f"(skip: no changes; chunks={old.get('chunks_total', '?')})"
            )
            _log(log_path, f"[{ended}] {summary}")
            _log(
                log_path,
                f"[{ended}] end ok elapsed skip files_added=0 "
                f"files_changed=0 files_deleted=0",
            )
            return 0

        chunks_total = rebuild(
            kb_dir, out_dir, args.chunk_size, args.chunk_overlap
        )
        write_index_manifest(
            out_dir,
            kb_dir=kb_dir,
            chunk_size=args.chunk_size,
            chunk_overlap=args.chunk_overlap,
            embedding_model=DEFAULT_EMBEDDING_MODEL,
            chunks_total=chunks_total,
        )
        size_b = index_size_bytes(out_dir)

        ended = _utc_now()
        day = ended[:10]
        summary = (
            f"index updated at {day}, {len(added)} files added, "
            f"{len(changed)} changed, {len(deleted)} deleted, "
            f"chunks={chunks_total}, index_bytes={size_b}, 0 errors"
        )
        _log(log_path, f"[{ended}] {summary}")
        _log(
            log_path,
            f"[{ended}] end ok files_added={len(added)} "
            f"files_changed={len(changed)} files_deleted={len(deleted)} "
            f"chunks_total={chunks_total} index_size_bytes={size_b}",
        )
        return 0
    except Exception as exc:  # noqa: BLE001 — cron: лог + non-zero
        ended = _utc_now()
        _log(log_path, f"[{ended}] ERROR: {exc}")
        _log(log_path, traceback.format_exc().rstrip())
        _log(log_path, f"[{ended}] end failed, 1 errors")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
