#!/usr/bin/env python3
"""Task7: прогон golden set → JSONL + coverage_report.md."""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from rag.pipeline import DONT_KNOW, ask_detailed  # noqa: E402

GOLDEN = ROOT / "Task7" / "golden_questions.txt"
EVAL_OUT = ROOT / "Task7" / "eval_results.jsonl"
REPORT = ROOT / "Task7" / "coverage_report.md"
SAMPLE_LOG = ROOT / "Task7" / "logs.jsonl"


@dataclass
class GoldenItem:
    id: str
    expect: str
    question: str
    must_contain: list[str]


def _parse_golden(path: Path) -> list[GoldenItem]:
    items: list[GoldenItem] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3:
            continue
        gid, expect_raw, question = parts[0], parts[1], parts[2]
        expect = expect_raw.replace("expect=", "").strip().lower()
        must: list[str] = []
        if len(parts) >= 4 and parts[3].startswith("must_contain="):
            raw = parts[3].removeprefix("must_contain=").strip()
            must = [m.strip() for m in raw.split(",") if m.strip()]
        items.append(
            GoldenItem(id=gid, expect=expect, question=question, must_contain=must)
        )
    return items


_UNKNOWN_OK = (
    "не знаю",
    "нет информации",
    "нет в базе",
    "не связан",
    "не связана",
    "отсутствует в",
    "недостаточно данных",
    "не указывает",
    "не имеет отношения",
    "не имеет ответа",
)


def _score(item: GoldenItem, answer: str) -> bool:
    text = (answer or "").strip()
    low = text.lower()
    if item.expect == "unknown":
        # мягкий отказ тоже ок (модель часто не пишет буквально «Я не знаю»)
        return any(m in low for m in _UNKNOWN_OK)
    if not text or DONT_KNOW.lower() == low:
        return False
    for needle in item.must_contain:
        if needle.lower() not in low:
            return False
    return True


def _persist(rows: list[dict], items: list[GoldenItem]) -> None:
    lines = [json.dumps(r, ensure_ascii=False) for r in rows]
    EVAL_OUT.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    SAMPLE_LOG.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    _write_report(items, rows)


def _write_report(
    items: list[GoldenItem],
    rows: list[dict],
) -> None:
    total = len(rows)
    ok = sum(1 for r in rows if r["correct"])
    failed = [r for r in rows if not r["correct"]]
    gaps = [r for r in rows if r["expect"] == "unknown"]
    gaps_ok = sum(1 for r in gaps if r["correct"])
    known = [r for r in rows if r["expect"] == "known"]
    known_ok = sum(1 for r in known if r["correct"])
    latencies = [r["latency_ms"] for r in rows]
    avg_lat = sum(latencies) / len(latencies) if latencies else 0.0
    pending = len(items) - total

    weak_topics: list[str] = []
    for r in failed:
        weak_topics.append(f"- `{r['id']}` ({r['expect']}): {r['query'][:80]}")

    body = f"""# Task7 — отчёт покрытия и качества

Сгенерировано `scripts/evaluate.py` по [`golden_questions.txt`](golden_questions.txt).

## Метрики

| Метрика | Значение |
| --- | --- |
| Прогнано / всего | {total}/{len(items)} |
| Correct (accuracy) | {ok}/{total} ({100 * ok / total if total else 0:.0f}%) |
| Known OK | {known_ok}/{len(known)} |
| Unknown OK (отказ) | {gaps_ok}/{len(gaps) if gaps else 0} |
| Avg latency | {avg_lat:.0f} ms |
| Не завершено | {pending} |
| Искусственных пробелов в KB | 3 (`faq_bonus`, `sop_cold_chain`, `drug_vestarin`) |

## Темы, где бот часто «слеп» / failed

Искусственные пробелы (ожидаемый отказ):

- HelixPoints / бонусы (`faq_bonus.md` удалён)
- Холодовая цепь (`sop_cold_chain.md` удалён)
- Вестарин (`drug_vestarin.md` удалён)
- Out-of-KB: HyperRelay, планета Ти'лора

Failed на этом прогоне:

{chr(10).join(weak_topics) if weak_topics else "- нет"}

## Нерелевантные источники

Смотрите поле `sources` в [`eval_results.jsonl`](eval_results.jsonl) и [`logs.jsonl`](logs.jsonl):
если для known приходят чужие SOP/FAQ — ужесточить `SCORE_THRESHOLD` или переписать чанки/заголовки.

## Рекомендации

1. Вернуть в `knowledge_base/` карточки из [`kb_gaps/`](kb_gaps/) после демо пробелов (или держать private KB).
2. Для компании: private `knowledge_base_` + ACL; не класть сырые SOP работодателя в public.
3. Настроить `SCORE_THRESHOLD`, чтобы «далёкие» хиты не кормили LLM.
4. `OLLAMA_NUM_PREDICT=256` — без лимита модель может «зациклиться» на минуты.
5. Логи запросов (`QUERY_LOG_PATH`) — вход для приоритизации дописывания KB.

## Диаграммы

- Sequence: [`../docs/c4/rag_query_eval_sequence.puml`](../docs/c4/rag_query_eval_sequence.puml)
- C4 analytics: [`../docs/c4/rag_quality_analytics.puml`](../docs/c4/rag_quality_analytics.puml)
"""
    REPORT.write_text(body, encoding="utf-8")


def main() -> None:
    items = _parse_golden(GOLDEN)
    if not items:
        raise SystemExit(f"Пустой golden set: {GOLDEN}")

    EVAL_OUT.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []

    # догон: если уже есть частичный eval_results — пропускаем id
    done_ids: set[str] = set()
    if EVAL_OUT.exists():
        for line in EVAL_OUT.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                prev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if prev.get("id") and prev.get("status") != "interrupted":
                rows.append(prev)
                done_ids.add(str(prev["id"]))
        if done_ids:
            print(f"Resume: уже есть {len(done_ids)} строк → {EVAL_OUT}")

    print(f"Golden: {len(items)} вопросов → {EVAL_OUT}")
    try:
        for item in items:
            if item.id in done_ids:
                print(f"[{item.id}] skip (already done)")
                continue
            t0 = time.perf_counter()
            try:
                result = ask_detailed(item.question)
                latency_ms = (time.perf_counter() - t0) * 1000
                correct = _score(item, result.answer)
                sources = []
                for d in result.docs:
                    src = d.metadata.get("source") or d.metadata.get("chunk_id")
                    if src and src not in sources:
                        sources.append(str(src))
                preview = (result.answer or "")[:200]
                answer_length = len(result.answer or "")
                chunks_found = bool(result.docs)
                err = None
            except Exception as exc:
                latency_ms = (time.perf_counter() - t0) * 1000
                correct = False
                sources = []
                preview = f"ERROR: {exc}"
                answer_length = 0
                chunks_found = False
                err = str(exc)
            row = {
                "id": item.id,
                "query": item.question,
                "expect": item.expect,
                "correct": correct,
                "answer_length": answer_length,
                "chunks_found": chunks_found,
                "sources": sources,
                "latency_ms": round(latency_ms, 1),
                "answer_preview": preview,
                "status": "error" if err else ("ok" if correct else "fail"),
            }
            if err:
                row["error"] = err
            rows.append(row)
            done_ids.add(item.id)
            _persist(rows, items)
            print(
                f"[{item.id}] expect={item.expect} correct={correct} "
                f"{latency_ms:.0f}ms sources={sources[:3]}"
                + (f" ERR={err}" if err else "")
            )
    except KeyboardInterrupt:
        print("\nInterrupted — partial results saved.")
        _persist(rows, items)
        raise SystemExit(130) from None

    _persist(rows, items)
    ok = sum(1 for r in rows if r["correct"])
    print(f"\nAccuracy: {ok}/{len(rows)} → {REPORT}")


if __name__ == "__main__":
    main()
