# Task3 — Создание векторного индекса

Кратко: тексты из `knowledge_base/` режем на чанки → каждый чанк превращаем в вектор (эмбеддинг) → складываем векторы в FAISS. Потом по вопросу ищем «похожие» чанки. **LLM на этом шаге не нужен** — только модель эмбеддингов.

---

## Что получилось в итоге

| Артефакт | Путь |
|----------|------|
| FAISS-индекс | `index/faiss/index.faiss` |
| Docstore (тексты + метаданные чанков) | `index/faiss/index.pkl` |
| Скрипт сборки | `scripts/build_index.py` |
| Загрузка / поиск | `rag/vector_store.py` → `load_vector_store` |
| Примеры запросов | [`query_examples.md`](query_examples.md) |

**Метрики прогона (Task3):** 48 документов → **48 чанков**. Первый прогон ~**62.4 с** (скачивание весов MiniLM); повторная сборка на той же машине ~**10 с**.  
**Сейчас (после Task7 kb_gaps):** **46** `.md` → **46** чанков — см. [`Project_template.md`](../Project_template.md) §3.2.

---

## Модель эмбеддингов (не путать с LLM)

| | |
|--|--|
| **Название** | `sentence-transformers/all-MiniLM-L6-v2` |
| **Ссылка** | https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 |
| **Размерность вектора** | **384** чисел на чанк |
| **Где крутится** | локально (CPU), через `sentence-transformers` |
| **Зачем** | перевести текст в вектор, чтобы искать «похожие» фрагменты |

Ollama / GPT / Telegram здесь **не участвуют**. Они появятся позже (ответ бота). Индекс = только embeddings + FAISS.

---

## База знаний

- Учебный корпус **HelixPharm**: файлы `knowledge_base/*.md`
- В индекс **не** берём `knowledge_base/README.md`
- `bought_together.jsonl` не индексируем отдельно — есть `bought_together.md`
- Документов в индексе: **48**

---

## Чанкинг

Текст целиком в один вектор класть плохо (размытый смысл). Режем на куски:

- Сплиттер: `RecursiveCharacterTextSplitter` (LangChain) — **реально вызывается** в `scripts/build_index.py`
- `CHUNK_SIZE=1000`, `CHUNK_OVERLAP=150` символов (см. `.env.example`)
- На каждый чанк метаданные: `source` (путь файла), `title` (заголовок `# ...`), `chunk_id` (`имяфайла_0000`)

**Почему 48 docs → 48 chunks?** Учебные SOP/FAQ короче 1000 символов, поэтому сплиттер не режет файл дальше — один документ = один чанк. Это не «сплиттер выключен»: при `CHUNK_SIZE=400` (или на длинных private SOP) чанков станет больше одного на файл. Для сдачи оставили 1000 — разумный размер под бриф (100–300 слов).

---

## Векторная БД: FAISS

1. Для каждого чанка модель считает вектор длины 384.
2. Векторы кладём в **FAISS** (IndexFlatL2 — точный поиск по L2-расстоянию; меньше score = ближе).
3. LangChain `FAISS.save_local` пишет на диск:
   - `index.faiss` — сами векторы
   - `index.pkl` — тексты чанков + метаданные

Загрузка позже (Task4+):

```python
from rag.vector_store import load_vector_store
store = load_vector_store(path="index/faiss", kind="faiss")
hits = store.similarity_search("Что такое Аэромил?", k=5)
```

`VECTOR_STORE=faiss` сейчас. `qdrant` / `pgvector` — только stub (`NotImplementedError`), в сдачу не внедряем.

---

## Что ставим и зачем

Из `requirements.txt` (для Task3 важны эти пакеты):

| Пакет | Роль |
|-------|------|
| `sentence-transformers` | модель MiniLM, считает эмбеддинги |
| `faiss-cpu` | векторный индекс на CPU |
| `langchain` / `langchain-community` | обёртка FAISS + HuggingFaceEmbeddings |
| `langchain-text-splitters` | `RecursiveCharacterTextSplitter` |
| `python-dotenv` | чтение `.env` (`CHUNK_SIZE` и т.д.) |

`python-telegram-bot` в requirements уже есть под следующие задания — для индекса **не нужен**.

Первый прогон дополнительно **скачивает веса MiniLM** (~80 MB) в кэш Hugging Face (`~/.cache/huggingface/...`). Нужен интернет один раз.

---

## Пошагово: как собрать у себя

Команды из **корня этого репозитория** (папка, где лежат `knowledge_base/`, `scripts/`, `requirements.txt`):

```bash
# перейти в корень репо (подставьте свой путь к клону)
cd /path/to/architecture-pro-quantumforge

# 1) Изолированное Python-окружение (один раз)
python3 -m venv .venv
source .venv/bin/activate

# 2) Зависимости (один раз или после смены requirements.txt)
pip install -U pip
pip install -r requirements.txt

# 3) Опционально: параметры чанкинга
# cp .env.example .env
# в .env пишите KEY=value без export; .env в git не коммитьте

# 4) Собрать индекс + 3 тестовых запроса
python scripts/build_index.py --smoke

# 5) Убедиться, что файлы индекса на месте
ls -la index/faiss/
# ожидаем: index.faiss  index.pkl
```

Повторная активация в новом терминале — снова `source .venv/bin/activate` из корня репо, затем `python scripts/build_index.py --smoke`.

Без smoke (только пересборка индекса):

```bash
python scripts/build_index.py
```

---

## Что делает `build_index.py`

1. Читает все `knowledge_base/*.md` (кроме README).
2. Режет на чанки, вешает `source` / `title` / `chunk_id`.
3. Считает эмбеддинги MiniLM.
4. Пишет FAISS в `index/faiss/`.
5. Печатает `documents=…`, `chunks=…`, `elapsed_sec=…`.
6. С `--smoke` загружает индекс и ищет по 3 вопросам — вывод в [`query_examples.md`](query_examples.md).

---

## Как читать результат поиска

В FAISS через LangChain **score = L2 distance**: **меньше = ближе** к запросу.  
В топе должны быть файлы по смыслу — не идеальный chat-ответ, а **релевантные куски текста** для будущего RAG.

**Ограничение MiniLM (EN-biased):** запросы вроде «возврат Rx» могут тянуть соседние Rx-темы (`sop_otpusk_rx`, карточки препаратов), а не сразу `sop_vozvrat.md`. Индекс при этом валиден. В Task4: порог «не знаю», rephrase / уточнение запроса, `TOP_K`, при необходимости multilingual embeddings — без переписывания пайплайна индекса.

---

## Связь с шаблоном сдачи

Те же факты кратко в [`Project_template.md`](../Project_template.md) (задание 3).
