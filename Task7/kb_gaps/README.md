# Искусственные пробелы (Task7)

Файлы вынесены из `knowledge_base/` для проверки «слепых» тем:

| Файл | Тема |
| --- | --- |
| `faq_bonus.md` | HelixPoints / бонусы |
| `sop_cold_chain.md` | холодовая цепь |
| `drug_vestarin.md` | препарат Вестарин |

Исходники в `Task2/source/` не трогали. Кросс-ссылки на эти темы в остальных `.md` / `bought_together.jsonl` тоже вычищены (иначе LLM домысливает). В т.ч. режим `+2…+8 °C` и пример Иммунова убраны из `sop_hranenie.md`.

После удаления / чистки обязательно:

```bash
python scripts/build_index.py
# или: python scripts/update_index.py
```
