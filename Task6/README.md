# Task6 — Ежедневное обновление базы знаний

Автообновление FAISS: сканируем `knowledge_base/`, по **sha256** решаем, нужен ли rebuild, пишем лог. Расписание — cron 06:00. Итог — в [`Project_template.md`](../Project_template.md) (задание 6).

---

## Артефакты

| Артефакт | Путь |
|----------|------|
| Скрипт обновления | [`scripts/update_index.py`](../scripts/update_index.py) |
| Общий load/chunk | [`rag/indexing.py`](../rag/indexing.py) |
| State (sha256 + mtime) | `index/faiss/manifest.json` (`build_index` и `update_index`) |
| Пример crontab | [`crontab.example`](crontab.example) |
| Пример лога | [`example_log.txt`](example_log.txt) |
| C4 процесс | [`docs/c4/index_update_process.puml`](../docs/c4/index_update_process.puml) |

Runtime-лог: `logs/update_index.log` .

---

## Источник и подхват

- Папка: `knowledge_base/*.md` (без `README.md`), как в Task3.
- Fingerprint: **sha256** (+ mtime/size в manifest для ops). Rebuild только при смене содержимого / added / deleted (или chunk/model params). `touch` без правки → skip.
- Есть дельта → **полный rebuild**. Нет → skip, exit 0.
- `build_index.py` тоже пишет `manifest.json`, чтобы state не разъезжался с индексом.
- Работающий бот / CLI **не** рестартуют: на каждом запросе `load_vector_store` сверяет mtime/size `index.faiss`, `index.pkl`, `manifest.json` с кэшем в памяти и при смене перечитывает FAISS. Пока cron пишет файлы, при ошибке reload остаётся предыдущая версия.

В проде тот же скрипт становится воркером: документы из **S3**, события через **очередь** (см. корневой README и §6.5 в шаблоне).

---

## Запуск

```bash
# из корня репо, venv с requirements.txt
python scripts/update_index.py

# принудительный rebuild
python scripts/update_index.py --force

# другой лог / пути
python scripts/update_index.py --log logs/update_index.log --out index/faiss
```

Проверка вручную:

1. `python scripts/update_index.py` — первый раз (нет manifest) пересоберёт индекс.
2. Повтор без правок KB — в логе `0 files added` / skip.
3. Добавить или править любой `knowledge_base/*.md` → снова запуск → в логе `files_added` / `files_changed`, новый `chunks_total`.
4. Бот или `cli_rag.py` уже запущены: следующий вопрос идёт по новому индексу (в логе бота `FAISS index reloaded`). Рестарт процесса не нужен.

---

## Cron

См. [`crontab.example`](crontab.example): ежедневно в **06:00**. Лог пишет скрипт (`--log`); **не** редиректить stdout в тот же файл — иначе дубли строк.

**Ошибки:** traceback в лог, exit 1; mail от cron (если настроен); auto-retry нет — следующий тик или `python scripts/update_index.py --force`.

---

## Связь с Task3

Полная сборка: `python scripts/build_index.py` — тот же `rag/indexing.py` + `FaissVectorStore` + `write_index_manifest`. Task6 добавляет детект изменений по sha256 и лог под cron.
