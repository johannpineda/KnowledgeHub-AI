from app.ingest import chunk_text

def test_chunk_text_produces_chunks():
    chunks = list(chunk_text("a" * 3000))
    assert len(chunks) >= 2
    assert all(chunks)
