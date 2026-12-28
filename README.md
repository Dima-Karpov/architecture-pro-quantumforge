# QuantumForge Software — RAG-бот по базе знаний

Проектная работа седьмого спринта курса «Архитектор ПО» (Яндекс Практикум).

Кейс компании **QuantumForge Software**: финско-эстонская продуктовая компания (HQ в Хельсинки, R&D в Таллине). Флагман — SaaS «Digital Twin» для моделирования промышленных объектов; часть выручки — консалтинг по интеграции в SCADA. Нужен внутренний ассистент по документации: RAG-бот в Telegram на локальном стеке (LangChain + FAISS + Ollama), чтобы ответы опирались на базу знаний, а не на «память» модели.

Публичная база сдачи — вымышленная аптека **HelixPharm** (фейковые факты + `terms_map`). Сырые SOP работодателя в public не кладём.

## Как устроен репозиторий

Публичный репозиторий. Семь каталогов — по одному на задание. Сдача — **один PR** со всеми решениями. Рабочая ветка: `rag` → PR в `main`. После отправки ссылки на ревью правки не вносим, пока не ответит ревьюер.

Ответы по заданиям — [`Project_template.md`](Project_template.md). Схемы `.puml` → SVG через [GitHub Actions](.github/workflows/plantuml.yml). C4 / sequence: [`docs/c4/`](docs/c4/).

## Что должно лежать в PR

| Каталог / артефакт | Содержимое |
| --- | --- |
| `Task1`–`Task7` | решения по заданиям; Task7 — golden / логи / evaluate / отчёт |
| `Project_template.md` | сводные ответы 1–7 |
| `knowledge_base/` | HelixPharm (public) |
| `docs/c4/` | PlantUML (runtime, index update, sequence RAG, C4 analytics) |
| `screenshots/` | демо бота |
| `Dockerfile` / `docker-compose.yml` | бот + volume FAISS; Ollama на хосте |
| Telegram | рабочий бот для демо |

## Стек

- Python 3.11, LangChain, FAISS, Sentence-Transformers (`all-MiniLM-L6-v2`)
- Ollama (локальный LLM), python-telegram-bot
- Абстракции: `LLM_PROVIDER=ollama|openai|yandex`, `VECTOR_STORE=faiss` (qdrant/pgvector — stub)

## Быстрый старт (локально)

```bash
cp .env.example .env
# TELEGRAM_BOT_TOKEN=, OLLAMA_MODEL=llama3.1:8b, FAISS_INDEX_PATH=index/faiss

python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Ollama на хосте (отдельный терминал)
ollama serve
ollama pull llama3.1:8b

# индекс (обязательно после Task7 kb_gaps)
python scripts/build_index.py

python scripts/cli_rag.py          # smoke без Telegram
python scripts/evaluate.py         # Task7: golden → logs + coverage_report
python scripts/bot.py              # Telegram
```

Подробнее Task7: [`Task7/README.md`](Task7/README.md).

## Docker

Бот в контейнере, **Ollama на хосте** (порт 11434). Индекс монтируется volume.

```bash
# .env с TELEGRAM_BOT_TOKEN; Ollama уже запущена на хосте
ollama serve
ollama pull llama3.1:8b

# индекс собран локально (index/faiss)
docker compose up --build -d
docker compose logs -f bot
docker compose down
```

В `docker-compose.yml` задано `OLLAMA_BASE_URL=http://host.docker.internal:11434` и `extra_hosts` для Linux. Evaluate/CLI в Docker для сдачи не обязательны.

## Перенос в компанию

| Рычаг | PoC (сдача) | Компания |
| --- | --- | --- |
| `LLM_PROVIDER` | `ollama` | реализовать ветки `openai` / `yandex` в `rag/llm.py`, ключи в секретнице |
| `VECTOR_STORE` | `faiss` | stub → `qdrant` / `pgvector` при multi-instance / Postgres+ACL |
| База знаний | public HelixPharm | private `knowledge_base_` + ACL (S3); сырые SOP/клиенты не в public git |
| Обновление индекса | cron + `update_index.py` | S3 + очередь → тот же скрипт как воркер |
| Качество | golden + `evaluate.py` + query log | CI/cron после обновления индекса |

## Ссылки

- Запуск демо / injection: [`Task5/README.md`](Task5/README.md)
- Обновление индекса: [`Task6/README.md`](Task6/README.md)
- Аналитика покрытия: [`Task7/README.md`](Task7/README.md)
