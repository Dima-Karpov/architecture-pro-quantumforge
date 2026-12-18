# Task4 — RAG-бот с техниками промптинга

Пайплайн: вопрос → эмбеддинг (MiniLM) → поиск в FAISS → промпт (Few-shot + CoT) → LLM (Ollama) → ответ в консоль или Telegram.

Примеры вопросов/ответов: [`dialogs.md`](dialogs.md). Сводка в [`Project_template.md`](../Project_template.md) §4. Схема: [`docs/c4/rag_container.puml`](../docs/c4/rag_container.puml).

## Что должно быть заранее

| Что | Зачем |
| --- | --- |
| Python 3.11+ | запуск скриптов |
| [Ollama](https://ollama.com) | локальная LLM (бесплатно) |
| Токен Telegram-бота | от [@BotFather](https://t.me/BotFather) → `/newbot` |
| Индекс `index/faiss/` | уже в репо после Task3; иначе собрать заново |

---

## 1. Один раз: окружение Python

В корне репозитория:

```bash
cd /architecture-pro-quantumforge

python3.11 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

Каждый новый терминал перед работой:

```bash
cd /architecture-pro-quantumforge
source .venv/bin/activate
```

---

## 2. Один раз: Ollama (LLM)

Установи приложение Ollama с сайта, затем в терминале:

```bash
ollama pull llama3.1:8b
```

Проверка, что сервис жив:

```bash
curl http://127.0.0.1:11434/api/tags
```

Если команда не отвечает — открой приложение Ollama на Mac и повтори.

---

## 3. Один раз: файл `.env`

```bash
cp .env.example .env
```

Открой `.env` и заполни минимум так:

```env
TELEGRAM_BOT_TOKEN=токен_от_BotFather
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=llama3.1:8b
VECTOR_STORE=faiss
FAISS_INDEX_PATH=index/faiss
TOP_K=5
```

- `TELEGRAM_BOT_TOKEN` — только для Telegram-бота; для CLI можно оставить пустым.
- `.env` **не коммитить** (секреты).
- Опционально: раскомментируй `SCORE_THRESHOLD=0.78` — если все найденные чанки «далеко», сразу ответ «Я не знаю» без вызова LLM.

---

## 4. Индекс FAISS (если папки ещё нет)

В репо обычно уже лежит `index/faiss/`. Если нет или менял `knowledge_base/`:

```bash
source .venv/bin/activate
python scripts/build_index.py
# проверка поиска без LLM:
python scripts/build_index.py --smoke
```

---

## 5. Запуск: консоль (проще проверить RAG)

Терминал 1 — Ollama уже работает в фоне.

```bash
source .venv/bin/activate
python scripts/cli_rag.py
```

Пишешь вопрос после `>`, Enter — бот печатает шаги рассуждения и ответ.  
Выход: пустая строка или `exit`.

Примеры вопросов:

- `Что такое Аэромил и как его отпускать?`
- `Что часто покупают вместе с Аэромил?`
- `Какая технология питает HyperRelay?` → ожидаем «Я не знаю»

---

## 6. Запуск: Telegram

1. В `.env` должен быть валидный `TELEGRAM_BOT_TOKEN`.
2. Ollama запущена, индекс на месте, venv активен.
3. В **отдельном** терминале (пока скрипт крутится — бот онлайн):

```bash
source .venv/bin/activate
python scripts/bot.py
```

В логе должно быть что-то вроде `polling…`.

4. В Telegram открой своего бота → `/start` → напиши вопрос текстом.
5. Остановка бота: `Ctrl+C` в том терминале.

Пока `python scripts/bot.py` не запущен, бот в Telegram **не отвечает**.

---

## 7. Что где лежит в коде

| Модуль | Роль |
| --- | --- |
| [`rag/pipeline.py`](../rag/pipeline.py) | полный цикл `ask()` |
| [`rag/prompts.py`](../rag/prompts.py) | CoT + Few-shot |
| [`rag/llm.py`](../rag/llm.py) | `LLM_PROVIDER` (ollama / stub) |
| [`rag/vector_store.py`](../rag/vector_store.py) | FAISS |
| [`scripts/cli_rag.py`](../scripts/cli_rag.py) | консоль |
| [`scripts/bot.py`](../scripts/bot.py) | Telegram |

---

## Если что-то не работает

| Симптом | Что проверить |
| --- | --- |
| `Задайте TELEGRAM_BOT_TOKEN` | токен в `.env`, файл в корне репо |
| Ошибка связи с Ollama | приложение Ollama запущено; `OLLAMA_BASE_URL`; модель скачана |
| Долго думает / грузит модель | первый запрос тянет MiniLM с Hugging Face; нужен интернет один раз |
| Бот молчит в Telegram | крутится ли `python scripts/bot.py`; не занят ли токен другим процессом |
| Ответы мимо базы | индекс `index/faiss`; пересобери `build_index.py` |
