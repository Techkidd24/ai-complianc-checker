from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.domain import DocumentChunk
from compliance_rag.ingest.chunking import chunk_page_text, extract_headings
from compliance_rag.retrieval.embeddings import embed_texts

def process_and_store_document_chunks(
    db: Session,
    document_id: str,
    doc_type: str,
    source_name: str,
    pages: List[Dict[str, Any]],
    target_words: int = 350,
    overlap_words: int = 60
) -> int:
    """
    Chunks pages, computes embeddings, and saves them to the DocumentChunk pgvector table.
    """
    total_saved = 0
    for p in pages:
        page_no = p.get("page")
        page_text = p.get("text", "")
        if not page_text:
            continue
            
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
        
        if not page_chunks:
            continue
            
        # Embed and save the chunks for this page
        texts = [c.text for c in page_chunks]
        embeddings = embed_texts(texts)
        
        db_chunks = []
        for c, embedding in zip(page_chunks, embeddings):
            db_chunk = DocumentChunk(
                document_id=document_id,
                page=c.page,
                section=c.section,
                chunk_index=c.chunk_index,
                text=c.text,
                embedding=embedding
            )
            db_chunks.append(db_chunk)
            
        db.add_all(db_chunks)
        db.commit()
        total_saved += len(db_chunks)

    return total_saved


def search_similar_chunks(
    db: Session,
    document_id: str,
    query_embedding: List[float],
    top_k: int = 6
) -> List[DocumentChunk]:
    """
    Searches for the most similar chunks within a specific document using pgvector cosine_distance.
    """
    # cosine_distance is an operator provided by pgvector.sqlalchemy
    results = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).order_by(
        DocumentChunk.embedding.cosine_distance(query_embedding)
    ).limit(top_k).all()
    
    return results

def search_all_regulations(
    db: Session,
    query_embedding: List[float],
    top_k: int = 6
) -> List[DocumentChunk]:
    """
    Searches across all regulation documents for the most similar chunks.
    """
    from app.models.domain import Document
    
    results = db.query(DocumentChunk).join(Document).filter(
        Document.doc_type == "regulation"
    ).order_by(
        DocumentChunk.embedding.cosine_distance(query_embedding)
    ).limit(top_k).all()
    
    return results
