from io import BytesIO
from pathlib import Path
from pypdf import PdfReader
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Document, Chunk
from app.rag import embed

def chunk_text(text: str):
    size, overlap = settings.chunk_size, settings.chunk_overlap
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        yield text[start:end].strip()
        if end == len(text):
            break
        start = max(start + 1, end - overlap)

def extract(filename: str, data: bytes):
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(data))
        for page_no, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            if text.strip():
                yield page_no, text
    elif suffix in {".txt", ".md"}:
        yield None, data.decode("utf-8", errors="replace")
    else:
        raise ValueError("supported file types: PDF, TXT, MD")

def ingest_document(db: Session, filename: str, content_type: str, data: bytes):
    doc = Document(filename=filename, content_type=content_type)
    db.add(doc)
    db.flush()

    pending = []
    idx = 0
    for page, text in extract(filename, data):
        for piece in chunk_text(text):
            if piece:
                pending.append((page, idx, piece))
                idx += 1

    if not pending:
        raise ValueError("document contained no extractable text")

    vectors = embed([x[2] for x in pending])
    for (page, chunk_index, content), vector in zip(pending, vectors):
        db.add(Chunk(
            document_id=doc.id, page=page, chunk_index=chunk_index,
            content=content, embedding=vector
        ))
    db.commit()
    db.refresh(doc)
    return doc, len(pending)
