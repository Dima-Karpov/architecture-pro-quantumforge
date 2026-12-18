# C4 / PlantUML

Сюда кладём `.puml`. SVG собирает GitHub Actions (`.github/workflows/plantuml.yml`) при push.

| Файл | Задание | Содержание |
| --- | --- | --- |
| [`rag_container.puml`](rag_container.puml) | Task4 | C4 Container: runtime RAG (Telegram/CLI → pipeline → FAISS / Ollama) |
| [`index_update_process.puml`](index_update_process.puml) | Task6 | C4: cron → update_index → KB → chunks/embeddings → FAISS + logs |
| (позже) sequence RAG | Task7 | Sequence-диаграмма пайплайна |
