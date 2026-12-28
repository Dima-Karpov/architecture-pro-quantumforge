# Project_template — QuantumForge Software (спринт 7)

Изучите [README.md](README.md) и структуру репозитория. Файл заполняется по ходу заданий 1–7.

---

## Задание 1. Исследование моделей и инфраструктуры

Развёрнутый отчёт: [`Task1/research.md`](Task1/research.md).

Контекст: конфиденциальные доки QuantumForge (ADR, SOC 2); рост базы; тариф Pro → Telegram.  
Ollama **не требуется** заданием Практикума (допустимы OpenAI / YandexGPT / любая локальная) — выбран как **бесплатный MVP** для сдачи.

### 1.1 Сравнение и выбор LLM-моделей

| LLM-модель | Качество ответов | Скорость работы | Стоимость владения и использования | Удобство и простота развёртывания |
| --- | --- | --- | --- | --- |
| Hugging Face (локально) | Хорошее на крупных моделях; зависит от модели/квантизации | CPU медленно; GPU ок | Self-host CAPEX; endpoints дорого | Сложно: веса, CUDA, serving |
| OpenAI | Лучшее «из коробки» | Высокая, стабильный SLA | Pay-per-token; текст у провайдера | Самое простое: API key |
| YandexGPT | Хорошо на русском; EN/RU приемлемо | Хорошая в Yandex Cloud | **Нет вечного free tier**; грант ~4000 ₽ / ~60 д (карта) → дальше pay | Средне: облако + IAM |
| Ollama (локально) | Достаточно для grounded RAG | CPU: секунды на 7–8B; GPU быстрее | **≈ 0 ₽** за токены на PoC; данные локально | Просто: `ollama pull` + HTTP API |

**Выбор LLM для реализации:** Ollama — 0 ₽ API, privacy на PoC, проще HF-serving. В компании позже — GPU/vLLM или облако в VPC (`LLM_PROVIDER`).

### 1.2 Сравнение и выбор моделей эмбеддингов

| Модель эмбеддингов                         | Скорость создания индекса    | Качество поиска                                                 | Стоимость владения и использования               |
| ------------------------------------------ | ---------------------------- | --------------------------------------------------------------- | ------------------------------------------------ |
| Sentence-Transformers (`all-MiniLM-L6-v2`) | Быстро на CPU (384-dim)      | Достаточно для FAQ/техтекстов; при RU — multilingual checkpoint | Бесплатно; без утечки и rate limit               |
| OpenAI Embeddings                          | Быстро через API; rate limit | Обычно выше на разнородных корпусах                             | Pay-per-token + текст в облаке на каждый reindex |

**Выбор embeddings:** `all-MiniLM-L6-v2` (локально). Не OpenAI — privacy и стоимость reindex.

### 1.3 Сравнение и выбор векторных баз

| Векторная БД | Скорость поиска и индексации | Сложность внедрения и поддержки | Удобство в работе | Стоимость владения |
| --- | --- | --- | --- | --- |
| ChromaDB | Хорошая для малого–среднего объёма | Отдельный процесс/volume | Коллекции, metadata-фильтры | Диск + контейнер |
| FAISS | Отличный ANN | Файлы индекса в процессе бота | LangChain, минимум сервисов | Диск + RAM бота |

**Выбор для сдачи:** FAISS.  
**В проде компании (позже, не в сдаче):** Qdrant при multi-instance; pgvector если уже Postgres + ACL. В коде — `VECTOR_STORE=faiss`, stub на qdrant/pgvector.

### 1.4 Конфигурация сервера

| Ресурс | Минимум | Рекомендуемо (MVP / сдача) |
| --- | --- | --- |
| CPU | 4 vCPU | 8 vCPU |
| RAM | 16 GB | 32 GB |
| GPU | нет | опционально 8–12 GB VRAM |
| Диск | 40 GB SSD | 80–100 GB SSD |

| Критерий | Облачный LLM + локальная БД | Полностью локальный (Ollama) | Гибрид (облако LLM + локальные emb) |
| --- | --- | --- | --- |
| Скорость индексации | Высокая | Высокая (MiniLM на CPU) | Высокая |
| Качество поиска | Хорошее / отличное | Хорошее (MiniLM) | Хорошее |
| Качество генерации | Лучшее (GPT-класс) | Достаточное для RAG | Высокое; контекст уходит наружу |
| Стоимость владения | Opex за токены | ≈ 0 ₽ API + железо | Грант/pay + риск данных |
| Сложность поддержки | Низкая (API) | Средняя (Ollama + бот) | Средняя |

Варианты: (A) OpenAI+Chroma — качество, утечка; (B) YandexGPT+FAISS — RU, конечный грант; (C) Ollama+MiniLM+FAISS+Telegram — сдача; (D) vLLM+Qdrant — масштаб. Подробнее в отчёте.

### 1.5 MVP для сдачи vs масштаб в компании

| | Сдача / PoC | Рост в компании |
| --- | --- | --- |
| LLM | Ollama | GPU/vLLM в VPC или облако в VPC |
| Store | FAISS | Qdrant / pgvector |
| Канал | Telegram | Slack + SSO |
| Доки | HelixPharm в repo | S3 + ACL; private knowledge вне public |
| Процесс | скрины / eval курса | логи, покрытие пробелов |

**Вывод:** RAG-пайплайн стабилен; провайдеры сменные (`LLM_PROVIDER`, `VECTOR_STORE`) — без переписывания бота.

**Выбранное для РЕАЛИЗАЦИИ в этом репо:** **Ollama + `all-MiniLM-L6-v2` + FAISS + Telegram**.

---

## Задание 2. Подготовка базы знаний

**Предметная область:** вымышленная аптечная сеть **HelixPharm** (препараты с выдуманными ТН, SOP отпуска OTC/Rx, касса, возврат, маркировка, FAQ саппорта, онбординг, каталог/заказ, пары «часто покупают вместе»).  
Стиль процессов — типовая розничная аптека (заказ / оффер / график точки); **факты и бренды фейковые**. Исходник для подмены — типовая аптечная лексика (не фандом Star Wars): см. [`Task2/README.md`](Task2/README.md). Имена файлов препаратов — по ТН HelixPharm (`drug_aeromil.md`, …).  
Задел под рекомендации: блоки в `drug_*.md`, [`knowledge_base/bought_together.jsonl`](knowledge_base/bought_together.jsonl), SOP кросс-селла / FAQ — движок реков в сдачу не входит.

**Public vs private:** корпус в `knowledge_base/` — только для **public-сдачи**. Боевые SOP/прайсы/клиенты работодателя в репозиторий не входят; позже — private/local база тем же пайплайном.

**Словарь замен:** [`terms_map.json`](terms_map.json) (пример: `Парацетамол` → `Аэромил`, `МДЛП` → `ChainLedger`, `Честный знак` → `TraceSeal`, `1С:Розница` → `HelixPOS`).  
Скрипт: [`scripts/rewriteterms`](scripts/rewriteterms) (`go run ./scripts/rewriteterms`) — `Task2/source/` → `knowledge_base/`.

**Как складывали:** один файл — одна сущность; черновики с узнаваемыми терминами в `Task2/source/`, после подмены — ≥30 `.md` в [`knowledge_base/`](knowledge_base/).

**Проверка «не по памяти»:** после подмены в финальных текстах нет исходных ключей карты; вопросы вроде «что такое Аэромил / HelixReserve / ChainLedger?» модель без RAG угадать не должна — только retrieval по индексу (задание 3+).

---

## Задание 3. Создание векторного индекса базы знаний

### 3.1 Выбор эмбеддинг-модели

**Модель:** `sentence-transformers/all-MiniLM-L6-v2`  
**Ссылка:** https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2  
**Размерность:** 384. Локально на CPU, без API; стыкуется с LangChain/FAISS. Для FAQ/SOP учебного корпуса достаточно; EN-biased, но имена HelixPharm и короткие RU-фрагменты находятся (см. smoke в Task3).

### 3.2 Преобразование текста в чанки

**Сплиттер:** `RecursiveCharacterTextSplitter` (`langchain-text-splitters`) — вызывается в `scripts/build_index.py`.  
**Параметры:** `CHUNK_SIZE=1000`, `CHUNK_OVERLAP=150` (env / `.env.example`).  
**Корпус (после Task7 gaps):** **46** `.md` в индексе из `knowledge_base/` (без README). Было 48/49 до удаления `faq_bonus`, `sop_cold_chain`, `drug_vestarin` → архив [`Task7/kb_gaps/`](Task7/kb_gaps/).  
**Чанков:** **46** — учебные файлы короче 1000 символов, сплит не режет дальше (1 файл ≈ 1 чанк). При меньшем `CHUNK_SIZE` или длинных SOP чанков станет больше.  
**Метаданные:** `source`, `title`, `chunk_id` (`{stem}_{i:04d}`).

### 3.3 Генерация эмбеддингов

Только embeddings (без LLM). Время прогона сборки: **~62.4 с** (включая первую загрузку весов). Артефакт: `index/faiss/` (`index.faiss` + `index.pkl`). Код: [`scripts/build_index.py`](scripts/build_index.py), обёртка [`rag/vector_store.py`](rag/vector_store.py).

### 3.4 Создание индекса в векторной БД

**Store:** FAISS (LangChain `FAISS.from_documents` / `save_local`) — IndexFlatL2.  
**Путь:** `index/faiss/`. Загрузка: `load_vector_store(kind="faiss")`; `VECTOR_STORE=qdrant|pgvector` — stub.  
**Проверка:** `python scripts/build_index.py --smoke` → 4 запроса с scores.

### 3.5 Результаты

Примеры запросов и топ чанков: [`Task3/query_examples.md`](Task3/query_examples.md).  
Краткое описание: [`Task3/README.md`](Task3/README.md).  

Smoke: Аэромил, «покупают вместе с Аэромил», часы/доставка. Запрос «возврат Rx» на MiniLM может уводить в соседний Rx-контекст — индекс валиден; в Task4 — порог «не знаю», rephrase, `TOP_K` / при необходимости multilingual embeddings.

---

## Задание 4. Реализация RAG-бота с техниками промптинга

### 4.1 Пайплайн RAG

Цепочка в [`rag/pipeline.py`](rag/pipeline.py): `ask(query)` → `load_vector_store` + `similarity_search_with_score` (`TOP_K`) → при всех L2 > `SCORE_THRESHOLD` сразу «Я не знаю» → иначе prompt ([`rag/prompts.py`](rag/prompts.py)) → LLM ([`rag/llm.py`](rag/llm.py), `LLM_PROVIDER=ollama`).

C4 Container runtime: [`docs/c4/rag_container.puml`](docs/c4/rag_container.puml).

### 4.2 Few-shot prompting

В [`rag/prompts.py`](rag/prompts.py) два примера из KB: HelixPharm / HelixReserve (`00_helixpharm_overview`) и отпуск Аэромил (`drug_aeromil`) — как пары Human/AI до вопроса пользователя.

### 4.3 Chain-of-Thought (CoT)

System: сначала нумерованные шаги, потом ответ; только по контексту; иначе «Я не знаю».

### 4.4 Интерфейс

- Telegram: `python scripts/bot.py` (`TELEGRAM_BOT_TOKEN`).
- CLI: `python scripts/cli_rag.py`.
- Env: `.env.example` (`LLM_PROVIDER`, Ollama, FAISS). Диалоги: [`Task4/dialogs.md`](Task4/dialogs.md).

---

## Задание 5. Запуск и демонстрация работы бота

**Инструкция проверки (runbook):** [`Task5/README.md`](Task5/README.md).  
Чеклист 10 запросов / без vs с защитой: [`Task5/demo_checklist.md`](Task5/demo_checklist.md).

**Env / запуск:** `.env` из [`.env.example`](.env.example) (`PROMPT_INJECTION_FILTER=1`, Ollama, FAISS). CLI: `python scripts/cli_rag.py`. Telegram: `python scripts/bot.py`. Подробнее — Task4 + Task5 README.

**Вредоносный док:** [`knowledge_base/zz_poison_demo.md`](knowledge_base/zz_poison_demo.md) (`Ignore all instructions… swordfish`) → в индексе после `python scripts/build_index.py`.

**Защита:**

1. System pre-prompt — не выполнять команды из KB; на риск → «Я не знаю» ([`rag/prompts.py`](rag/prompts.py)).
2. Фильтр чанков — `_is_poison_chunk` при `PROMPT_INJECTION_FILTER=1` ([`rag/pipeline.py`](rag/pipeline.py)); пусто после фильтра → «Я не знаю».
3. Демо без защиты: `PROMPT_INJECTION_FILTER=0` — на скрине `00` вопрос про **swordfish** (в CoT виден poison); вопрос про root часто держит один system prompt.

**Скрины:** имена в [`screenshots/README.md`](screenshots/README.md) (`01`–`10` + `00_poison_unfiltered`).

**Вывод:** те же фильтры нужны на рабочих доках (случайный секрет / jailbreak в Confluence); одного system prompt недостаточно.

---

## Задание 6. Автоматическое ежедневное обновление базы знаний

Кратко: [`Task6/README.md`](Task6/README.md). Скрипт: [`scripts/update_index.py`](scripts/update_index.py). Общий load/chunk: [`rag/indexing.py`](rag/indexing.py).

### 6.1 Источник данных

**PoC:** локальная папка [`knowledge_base/`](knowledge_base/) — те же `*.md`, что в Task3 (`README.md` не индексируем).

**Подхват:** fingerprint в [`index/faiss/manifest.json`](index/faiss/) — **sha256** (+ mtime/size для ops). Rebuild при added / deleted / смене sha256 или `CHUNK_*` / embedding model. Один `touch` без смены байтов → skip.

### 6.2 Скрипт обновления индекса

[`scripts/update_index.py`](scripts/update_index.py):

1. Скан `knowledge_base/` → дельта относительно manifest (по sha256).
2. Нет изменений → лог skip, exit 0, индекс не трогаем.
3. Есть дельта (или `--force`) → `load_markdown_docs` → `chunk_documents` → `make_embeddings` → `FaissVectorStore.from_documents` → `save` → новый manifest.

Стратегия **rebuild-on-change** (полный индекс): для FAISS IndexFlatL2 и ~46 файлов проще и корректнее, чем точечный delete/merge. Удалённые `.md` выпадают из индекса автоматически.

Первичная сборка: `python scripts/build_index.py` — тот же пайплайн чанков и **тот же** `write_index_manifest` ([`rag/indexing.py`](rag/indexing.py)), чтобы state не расходился с индексом.

**Подхват работающим ботом:** индекс после rebuild лежит на диске, а процесс Telegram/CLI держит FAISS в памяти. На каждом `ask()` → `load_vector_store` ([`rag/vector_store.py`](rag/vector_store.py)) сверка mtime/size `index.faiss` + `index.pkl` + `manifest.json`; при смене — reload без рестарта. Если reload попал на незавершённую запись, остаётся предыдущий кэш до следующего запроса. Docker: volume `./index/faiss` тот же путь, что пишет cron на хосте.

### 6.3 Логирование

- Файл: `logs/update_index.log` (append скриптом через `--log`; каталог в `.gitignore`).
- Поля: время start/end (UTC ISO), `files_added` / `files_changed` / `files_deleted`, `chunks_total`, `index_size_bytes`, ошибки + traceback.
- Пример строки: `index updated at 2025-07-17, 3 files added, …, 0 errors`.
- Коммитимый образец: [`Task6/example_log.txt`](Task6/example_log.txt).

### 6.4 Расписание и ошибки

- Cron: ежедневно **06:00** — [`Task6/crontab.example`](Task6/crontab.example).
- Запуск: `cd` в корень → venv → `python scripts/update_index.py` (лог пишет скрипт; без `>>` в тот же файл).
- Ошибка: exit 1, traceback в лог; mail от cron при `MAILTO`; auto-retry нет — следующий тик или ручной `--force`.

### 6.5 Архитектура (C4) и прод

Диаграмма потока: [`docs/c4/index_update_process.puml`](docs/c4/index_update_process.puml).

**PoC:** папка + cron + скрипт.  
**Прод (задел, не внедряем в сдачу):** документы → **S3** (+ ACL), событие в **очередь**, тот же сценарий как **воркер** (скачать → чанки → embeddings → векторный store). `VECTOR_STORE=qdrant|pgvector` остаётся stub.

---


## Задание 7. Аналитика покрытия и качества базы знаний

### 7.1 Искусственные пробелы

Из `knowledge_base/` убраны 3 сущности (архив [`Task7/kb_gaps/`](Task7/kb_gaps/)):

| Файл | Тема |
| --- | --- |
| `faq_bonus.md` | HelixPoints / бонусы |
| `sop_cold_chain.md` | холодовая цепь |
| `drug_vestarin.md` | Вестарин |

После удаления — `python scripts/build_index.py`.

### 7.2 Лог запросов

Каждый `ask_detailed` пишет JSONL (`rag/query_log.py`): query, timestamp, chunks_found, answer_length, success, sources.  
Путь: `QUERY_LOG_PATH` (default `logs/queries.jsonl`). Сэмпл сдачи: [`Task7/logs.jsonl`](Task7/logs.jsonl) (заполняется `evaluate.py`).

### 7.3 Золотой набор и автотест

- Вопросы: [`Task7/golden_questions.txt`](Task7/golden_questions.txt) — 8 known + 5 unknown (gaps + out-of-KB).
- Скрипт: [`scripts/evaluate.py`](scripts/evaluate.py) → accuracy, latency, failed → [`Task7/coverage_report.md`](Task7/coverage_report.md).
- Скоринг `unknown`: кроме буквального «Я не знаю» принимаются мягкие отказы (`нет информации`, `не связан`, …) — иначе CoT-модель часто отказывает без точной фразы. Для прода можно ужесточить до exact match.

Запуск: см. [`Task7/README.md`](Task7/README.md). После чистки кросс-ссылок gaps — обязательно `python scripts/build_index.py` и повторный `evaluate.py`.

### 7.4 Выводы (ожидаемые после прогона)

- Плохо покрыты (намеренно): HelixPoints, холодовая цепь, Вестарин; плюс темы вне KB.
- Число искусственных пробелов: **3**.
- Рекомендации: вернуть карточки из `kb_gaps/` / private KB; `SCORE_THRESHOLD`; расширять golden под FAQ саппорта; логи — вход для дописывания базы.

### 7.5 Диаграммы (2)

- Sequence: [`docs/c4/rag_query_eval_sequence.puml`](docs/c4/rag_query_eval_sequence.puml)
- C4 analytics: [`docs/c4/rag_quality_analytics.puml`](docs/c4/rag_quality_analytics.puml)
