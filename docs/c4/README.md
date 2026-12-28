# C4 / PlantUML

Сюда кладём `.puml`. SVG собирает GitHub Actions (`.github/workflows/plantuml.yml`) при push.

| Файл | Задание | Содержание |
| --- | --- | --- |
| [`rag_container.puml`](rag_container.puml) | Task4 | C4 Container: runtime RAG (Telegram/CLI → pipeline → FAISS / Ollama) |
| [`index_update_process.puml`](index_update_process.puml) | Task6 | C4: cron → update_index → KB → chunks/embeddings → FAISS + logs; бот/CLI подхватывают новый индекс |
| [`rag_query_eval_sequence.puml`](rag_query_eval_sequence.puml) (+ `.svg`) | Task7 | Sequence: запрос → retrieve → LLM → query log + evaluate |
| [`rag_quality_analytics.puml`](rag_quality_analytics.puml) (+ `.svg`) | Task7 | C4 Container: golden set → evaluate → pipeline / FAISS / отчёт |
