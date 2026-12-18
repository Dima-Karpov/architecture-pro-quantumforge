# Task7 — Аналитика покрытия и качества

Искусственные пробелы в KB, JSONL-лог запросов, golden set, `evaluate.py`, отчёт и **две** схемы (sequence + C4).

Итог — в [`Project_template.md`](../Project_template.md) (задание 7).

## Пробелы в базе

См. [`kb_gaps/`](kb_gaps/): из `knowledge_base/` убраны `faq_bonus.md`, `sop_cold_chain.md`, `drug_vestarin.md`.

**Обязательно** после клона/удаления/чистки кросс-ссылок:

```bash
python scripts/build_index.py
```

Вопросы с `?` задавайте **внутри** CLI/бота, не в zsh (иначе glob: `no matches found`).

## Артефакты

| Файл | Назначение |
| --- | --- |
| [`golden_questions.txt`](golden_questions.txt) | 13 вопросов (known + unknown/gaps) |
| [`logs.jsonl`](logs.jsonl) | лог/результаты для сдачи (заполняется evaluate) |
| [`eval_results.jsonl`](eval_results.jsonl) | появляется после прогона evaluate |
| [`coverage_report.md`](coverage_report.md) | метрики + рекомендации |
| [`../scripts/evaluate.py`](../scripts/evaluate.py) | автопроверка качества |
| [`../docs/c4/rag_query_eval_sequence.puml`](../docs/c4/rag_query_eval_sequence.puml) | sequence |
| [`../docs/c4/rag_quality_analytics.puml`](../docs/c4/rag_quality_analytics.puml) | C4 analytics |

Runtime-лог всех запросов бота/CLI: `logs/queries.jsonl` (`QUERY_LOG_PATH`), gitignored.

## Как запускать оценку

```bash
cp .env.example .env   # OLLAMA_*, FAISS_INDEX_PATH
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

ollama serve
ollama pull llama3.1:8b

python scripts/build_index.py
python scripts/evaluate.py
# → Task7/eval_results.jsonl, Task7/logs.jsonl, Task7/coverage_report.md
```

Docker (бот): см. корневой [`README.md`](../README.md) раздел **Docker**.
