#!/usr/bin/env python3
"""Apply terms_map.json replacements: Task2/source → knowledge_base."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MAP = ROOT / "terms_map.json"
DEFAULT_SRC = ROOT / "Task2" / "source"
DEFAULT_DST = ROOT / "knowledge_base"


def load_replacements(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    reps = data.get("replacements") or data
    if not isinstance(reps, dict):
        raise ValueError("terms_map must contain object 'replacements' or be a flat map")
    # skip meta-ish keys if flat map was used
    return {k: v for k, v in reps.items() if isinstance(v, str) and not k.startswith("_")}


def rewrite_text(text: str, replacements: dict[str, str]) -> str:
    # longest keys first so multi-word phrases win
    for src in sorted(replacements, key=len, reverse=True):
        text = text.replace(src, replacements[src])
    return text


def rewrite_tree(src_dir: Path, dst_dir: Path, replacements: dict[str, str]) -> int:
    dst_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for path in sorted(src_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".md", ".txt", ".jsonl"}:
            continue
        rel = path.relative_to(src_dir)
        out = dst_dir / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        raw = path.read_text(encoding="utf-8")
        out.write_text(rewrite_text(raw, replacements), encoding="utf-8")
        count += 1
    return count


def self_check(replacements: dict[str, str]) -> None:
    sample = "Парацетамол и МДЛП в типовая аптечная сеть"
    out = rewrite_text(sample, replacements)
    assert "Парацетамол" not in out
    assert "МДЛП" not in out
    assert "Аэромил" in out
    assert "ChainLedger" in out
    assert "HelixPharm" in out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--map", type=Path, default=DEFAULT_MAP)
    p.add_argument("--src", type=Path, default=DEFAULT_SRC)
    p.add_argument("--dst", type=Path, default=DEFAULT_DST)
    args = p.parse_args()

    if not args.map.is_file():
        print(f"missing map: {args.map}", file=sys.stderr)
        return 1
    if not args.src.is_dir():
        print(f"missing source dir: {args.src}", file=sys.stderr)
        return 1

    replacements = load_replacements(args.map)
    self_check(replacements)
    n = rewrite_tree(args.src, args.dst, replacements)
    print(f"rewrote {n} files → {args.dst}")
    if n < 30:
        print("warning: expected ≥30 knowledge files", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
