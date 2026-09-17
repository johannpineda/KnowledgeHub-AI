# 📚 KnowledgeHub AI — Enterprise RAG Assistant

**Python · FastAPI · OpenAI · PostgreSQL · pgvector · Docker**

> Turn internal documents into searchable, cited answers with semantic retrieval and real-time streaming.

![KnowledgeHub AI portfolio mockup](docs/knowledgehub-showcase.png)

> **Portfolio note:** the image above is a product mockup showing the intended UX. Any performance/relevance figures visible in the mockup are illustrative until independently benchmarked.

## What it does

KnowledgeHub AI is a runnable Retrieval-Augmented Generation backend for ingesting PDFs, Markdown, and text files; chunking and embedding their contents; storing vectors in PostgreSQL with pgvector; retrieving semantically relevant passages; and generating grounded answers with inline citations.

The repository implements the actual RAG path rather than a static demo:

```mermaid
flowchart LR
    U[PDF / TXT / MD] --> E[Text Extraction]
    E --> C[Chunking]
    C --> O[OpenAI Embeddings]
    O --> V[(PostgreSQL + pgvector)]
    Q[Question] --> QE[Query Embedding]
    QE --> V
    V --> R[Top-K Context]
    R --> L[OpenAI Chat Model]
    L --> A[Cited Answer]
```

## Features

- PDF, TXT, and Markdown ingestion
- Configurable chunk size and overlap
- OpenAI embeddings
- PostgreSQL + pgvector vector storage
- Cosine-distance semantic retrieval
- Grounded question answering
- Inline `[Source N]` citation prompting
- Source metadata returned with every answer
- Server-Sent Events token streaming
- Document listing/deletion
- FastAPI Swagger/OpenAPI documentation
- Health and readiness endpoints
- Docker Compose development environment
- GitHub Actions CI

## Run locally

Create an environment file:

```bash
cp .env.example .env
```

Add your OpenAI API key, then:

```bash
docker compose up --build
```

Open the API docs at:

```text
http://localhost:8000/docs
```

## Ingest a document

```bash
curl -X POST http://localhost:8000/api/v1/documents \
  -F "file=@./company-handbook.pdf"
```

Example response:

```json
{
  "id": "05db7e40-...",
  "filename": "company-handbook.pdf",
  "chunks": 84
}
```

## Ask a cited question

```bash
curl -X POST http://localhost:8000/api/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"What is the parental leave policy?","top_k":5}'
```

The API returns the generated answer plus the retrieved passages, filenames, pages, similarity scores, and chunk IDs used to construct it.

## Stream an answer

```bash
curl -N -X POST http://localhost:8000/api/v1/ask/stream \
  -H "Content-Type: application/json" \
  -d '{"question":"Summarize the deployment process."}'
```

The stream first emits retrieved sources, then answer tokens, then a completion event.

## API surface

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/v1/documents` | Upload and index a document |
| `GET` | `/api/v1/documents` | List indexed documents |
| `DELETE` | `/api/v1/documents/{id}` | Delete document + chunks |
| `POST` | `/api/v1/search` | Semantic vector search |
| `POST` | `/api/v1/ask` | RAG question answering |
| `POST` | `/api/v1/ask/stream` | Streaming RAG response |
| `GET` | `/healthz` | Liveness |
| `GET` | `/readyz` | Database readiness |

## Repository structure

```text
KnowledgeHub-AI/
├── app/
│   ├── config.py
│   ├── db.py
│   ├── ingest.py
│   ├── main.py
│   ├── models.py
│   ├── rag.py
│   └── schemas.py
├── docs/
├── tests/
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## RAG design decisions

**PostgreSQL + pgvector:** keeps metadata and embeddings in one durable system and is an excellent fit for a portfolio-scale enterprise RAG service before introducing a dedicated vector database.

**Grounding:** the model is instructed to answer only from retrieved context and cite `[Source N]`. The API also returns the exact retrieved chunks so citations can be rendered as clickable document/page references in a frontend.

**Streaming:** `/ask/stream` uses Server-Sent Events, which is simple to consume from browsers and gives the user immediate response feedback.

**Chunking:** the baseline uses overlapping character chunks. A production iteration can move to token-aware, heading-aware, or semantic chunking and evaluate retrieval quality against a labeled question set.


