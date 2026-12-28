FROM python:3.11-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY rag/ rag/
COPY scripts/ scripts/
COPY index/ index/
COPY knowledge_base/ knowledge_base/
COPY terms_map.json .

ENV PYTHONUNBUFFERED=1 \
    FAISS_INDEX_PATH=index/faiss \
    QUERY_LOG_PATH=logs/queries.jsonl \
    LLM_PROVIDER=ollama \
    VECTOR_STORE=faiss \
    OLLAMA_BASE_URL=http://host.docker.internal:11434

CMD ["python", "scripts/bot.py"]
