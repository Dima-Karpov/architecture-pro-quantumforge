"""Загрузка и чанкинг knowledge_base/ — общий код для build_index / update_index."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

ROOT = Path(__file__).resolve().parents[1]
KB_DIR = ROOT / "knowledge_base"
MANIFEST_NAME = "manifest.json"


def extract_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("# "):
            return s[2:].strip()
    return fallback


def load_markdown_docs(kb_dir: Path, root: Path | None = None) -> list[Document]:
    base = root or ROOT
    docs: list[Document] = []
    for path in sorted(kb_dir.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(base).as_posix()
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


def file_fingerprint(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    st = path.stat()
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "mtime": st.st_mtime,
        "size": st.st_size,
    }


def scan_kb_files(kb_dir: Path, root: Path | None = None) -> dict[str, dict[str, Any]]:
    """Fingerprint всех индексируемых *.md (без README)."""
    base = root or ROOT
    files: dict[str, dict[str, Any]] = {}
    for path in sorted(kb_dir.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        rel = path.relative_to(base).as_posix()
        files[rel] = file_fingerprint(path)
    return files


def index_size_bytes(out_dir: Path) -> int:
    total = 0
    for name in ("index.faiss", "index.pkl"):
        p = out_dir / name
        if p.is_file():
            total += p.stat().st_size
    return total


def write_index_manifest(
    out_dir: Path,
    *,
    kb_dir: Path,
    chunk_size: int,
    chunk_overlap: int,
    embedding_model: str,
    chunks_total: int,
    root: Path | None = None,
) -> Path:
    """Пишет manifest.json рядом с индексом (build_index и update_index)."""
    path = out_dir / MANIFEST_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
        "embedding_model": embedding_model,
        "chunks_total": chunks_total,
        "index_size_bytes": index_size_bytes(out_dir),
        "files": scan_kb_files(kb_dir, root or ROOT),
    }
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return path
