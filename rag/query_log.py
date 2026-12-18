"""Append JSONL query log for RAG analytics (Task7)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.documents import Document

_DONT_KNOW = "Я не знаю"
_PREVIEW_LEN = 200


def _log_path() -> Path:
    raw = os.getenv("QUERY_LOG_PATH", "logs/queries.jsonl").strip()
    return Path(raw)


def _sources(docs: list[Document]) -> list[str]:
    out: list[str] = []
    for d in docs:
        src = d.metadata.get("source") or d.metadata.get("chunk_id") or ""
        if src and src not in out:
            out.append(str(src))
    return out


def log_query(
    query: str,
    answer: str,
    docs: list[Document],
    *,
    success: bool | None = None,
) -> None:
    """Пишет одну строку JSONL. Ошибки записи глотаем — бот не должен падать."""
    path = _log_path()
    chunks_found = bool(docs)
    answer_s = (answer or "").strip()
    if success is None:
        # «успешный ответ» = есть текст и это не отказ «Я не знаю»
        success = bool(answer_s) and answer_s != _DONT_KNOW
    record = {
        "query": query,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "chunks_found": chunks_found,
        "num_chunks": len(docs),
        "answer_length": len(answer_s),
        "success": success,
        "sources": _sources(docs),
        "answer_preview": answer_s[:_PREVIEW_LEN],
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass
