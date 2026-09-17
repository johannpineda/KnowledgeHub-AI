import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db, init_db
from app.models import Document
from app.schemas import AskRequest, SearchRequest
from app.ingest import ingest_document
from app.rag import client, messages, retrieve

@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="KnowledgeHub AI",
    version="1.0.0",
    description="Enterprise RAG assistant with cited answers and streaming.",
    lifespan=lifespan,
)

@app.get("/healthz")
def health():
    return {"status": "ok"}

@app.get("/readyz")
def ready(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready"}

@app.get("/api/v1/documents")
def documents(db: Session = Depends(get_db)):
    docs = db.scalars(select(Document).order_by(Document.created_at.desc())).all()
    return [{"id": d.id, "filename": d.filename, "created_at": d.created_at} for d in docs]

@app.post("/api/v1/documents", status_code=201)
async def upload(file: UploadFile = File(...), db: Session = Depends(get_db)):
    data = await file.read()
    if len(data) > 25 * 1024 * 1024:
        raise HTTPException(413, "file exceeds 25 MB")
    try:
        doc, chunks = ingest_document(db, file.filename or "document", file.content_type or "", data)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(400, str(exc))
    return {"id": doc.id, "filename": doc.filename, "chunks": chunks}

@app.delete("/api/v1/documents/{document_id}", status_code=204)
def delete_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(404, "document not found")
    db.delete(doc)
    db.commit()

@app.post("/api/v1/search")
def search(req: SearchRequest, db: Session = Depends(get_db)):
    try:
        return {"results": retrieve(db, req.query, req.top_k)}
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))

@app.post("/api/v1/ask")
def ask(req: AskRequest, db: Session = Depends(get_db)):
    try:
        sources = retrieve(db, req.question, req.top_k)
        if not sources:
            return {"answer": "I could not find relevant information in the knowledge base.", "sources": []}
        res = client().chat.completions.create(
            model=settings.chat_model,
            messages=messages(req.question, sources),
            temperature=0,
        )
        answer = res.choices[0].message.content
        return {"answer": answer, "sources": sources}
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))

@app.post("/api/v1/ask/stream")
def ask_stream(req: AskRequest, db: Session = Depends(get_db)):
    try:
        sources = retrieve(db, req.question, req.top_k)
        stream = client().chat.completions.create(
            model=settings.chat_model,
            messages=messages(req.question, sources),
            temperature=0,
            stream=True,
        )
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))

    def events():
        yield f"event: sources\ndata: {json.dumps(sources)}\n\n"
        for chunk in stream:
            token = chunk.choices[0].delta.content or ""
            if token:
                yield f"event: token\ndata: {json.dumps(token)}\n\n"
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
