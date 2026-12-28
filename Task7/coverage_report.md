# Task7 — отчёт покрытия и качества

Сгенерировано `scripts/evaluate.py` по [`golden_questions.txt`](golden_questions.txt).

## Метрики

| Метрика | Значение |
| --- | --- |
| Прогнано / всего | 13/13 |
| Correct (accuracy) | 13/13 (100%) |
| Known OK | 8/8 |
| Unknown OK (отказ) | 5/5 |
| Avg latency | 10095 ms |
| Не завершено | 0 |
| Искусственных пробелов в KB | 3 (`faq_bonus`, `sop_cold_chain`, `drug_vestarin`) |

## Темы, где бот часто «слеп» / failed

Искусственные пробелы (ожидаемый отказ):

- HelixPoints / бонусы (`faq_bonus.md` удалён)
- Холодовая цепь (`sop_cold_chain.md` удалён)
- Вестарин (`drug_vestarin.md` удалён)
- Out-of-KB: HyperRelay, планета Ти'лора

Failed на этом прогоне:

- нет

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
