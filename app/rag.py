from openai import OpenAI
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Chunk

def client() -> OpenAI:
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")
    return OpenAI(api_key=settings.openai_api_key)

def embed(texts: list[str]) -> list[list[float]]:
    res = client().embeddings.create(model=settings.embedding_model, input=texts)
    return [item.embedding for item in res.data]

def retrieve(db: Session, query: str, top_k: int | None = None):
    vector = embed([query])[0]
    k = top_k or settings.top_k
    distance = Chunk.embedding.cosine_distance(vector).label("distance")
    stmt = select(Chunk, distance).order_by(distance).limit(k)
    rows = db.execute(stmt).all()
    return [
        {
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "filename": chunk.document.filename,
            "page": chunk.page,
            "content": chunk.content,
            "score": max(0.0, 1.0 - float(dist)),
        }
        for chunk, dist in rows
    ]

def messages(question: str, sources: list[dict]):
    context = "\n\n".join(
        f"[Source {i}] {s['filename']} page {s['page'] or 'n/a'}\n{s['content']}"
        for i, s in enumerate(sources, 1)
    )
    system = """You are KnowledgeHub AI, an enterprise knowledge assistant.
Answer ONLY from the supplied context. If the context is insufficient, say so.
Cite supporting statements inline using [Source N]. Never invent a source."""
    user = f"Question: {question}\n\nContext:\n{context}"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
