#!/usr/bin/env python3
"""Консольный REPL для RAG HelixPharm (без Telegram)."""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", category=DeprecationWarning)

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from rag.pipeline import ask  # noqa: E402


def main() -> None:
    print("HelixPharm RAG CLI. Пустая строка или exit / quit / q — выход.")
    while True:
        try:
            query = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not query or query.lower() in {"exit", "quit", "q"}:
            break
        try:
            print(ask(query))
        except Exception as exc:
            print(f"Ошибка RAG: {exc}")
        print()


if __name__ == "__main__":
    main()
