import json
import uuid
import numpy as np
from dataclasses import asdict
from compliance_rag.ingest.chunking import Chunk
from compliance_rag.retrieval.embeddings import embed_texts

def build_index(
    *,
    doc_type: str,
    source_name: str,
    pages: list[dict],
    target_words: int = 350,
    overlap_words: int = 60
) -> dict:
    """
    Creates an in-memory index:
      {
        "doc_type": ...,
        "source_name": ...,
        "chunks": [ {chunk fields + embedding} ... ]
      }
    """
    from ingest.chunking import chunk_page_text, extract_headings, Chunk

    chunks: list[Chunk] = []
    for p in pages:
        page_no = p.get("page")
        page_text = p.get("text", "")
        section = extract_headings(page_text)
        page_chunks = chunk_page_text(
            page_text,
            target_words=target_words,
            overlap_words=overlap_words,
            source_name=source_name,
            doc_type=doc_type,
            page=page_no,
            section=section
        )
        chunks.extend(page_chunks)

    if not chunks:
        raise RuntimeError("No text chunks created. PDF might be image-only (OCR needed).")

    # Embed in batches
    embeddings = []
    B = 96
    texts = [c.text for c in chunks]
    for i in range(0, len(texts), B):
        embeddings.extend(embed_texts(texts[i:i+B]))

    out_chunks = []
    for c, e in zip(chunks, embeddings):
        d = asdict(c)
        d["embedding"] = e
        out_chunks.append(d)

    return {"doc_type": doc_type, "source_name": source_name, "chunks": out_chunks}

# API-ready: No file I/O in this module. Use these functions in your API endpoints.

def load_index(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# def save_index and def load_index removed for API readiness.

def cosine(a: list[float], b: list[float]) -> float:
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    denom = (np.linalg.norm(va) * np.linalg.norm(vb)) + 1e-8
    return float(np.dot(va, vb) / denom)

def search(index: dict, *, query_embedding: list[float], top_k: int = 6) -> list[dict]:
    scored = []
    for ch in index["chunks"]:
        s = cosine(query_embedding, ch["embedding"])
        scored.append((s, ch))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored[:top_k]]
