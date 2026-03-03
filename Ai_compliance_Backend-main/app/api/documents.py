from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.models.domain import Document
from app.services.vector_store import process_and_store_document_chunks
from compliance_rag.ingest.pdf_extract import extract_pdf_pages

router = APIRouter(prefix="/api/documents", tags=["documents"])

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form(...), # 'plan' or 'regulation'
    source_name: str = Form(None),
    db: Session = Depends(get_db)
):
    if not doc_type or doc_type not in ["plan", "regulation"]:
        raise HTTPException(status_code=400, detail="doc_type must be 'plan' or 'regulation'")
        
    if not source_name:
        source_name = file.filename or "unknown"

    # Read bytes
    content = await file.read()
    
    # Extract text using RAG utility
    extraction_result: dict = extract_pdf_pages(content, include_metadata=True)
    pages: list[dict] = extraction_result.get("pages", [])
    
    if not pages:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")

    # Save to the database
    doc = Document(
        doc_type=doc_type,
        source_name=source_name,
        metadata_json=extraction_result.get("metadata", {})
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # Process chunks and embeddings
    total_chunks = process_and_store_document_chunks(
        db=db,
        document_id=doc.id,
        doc_type=doc_type,
        source_name=source_name,
        pages=pages
    )

    return {
        "message": "Document uploaded and processed successfully",
        "document_id": str(doc.id),
        "doc_type": doc.doc_type,
        "source_name": doc.source_name,
        "total_pages": len(pages),
        "total_chunks_saved": total_chunks
    }

from typing import Optional

@router.get("/")
def list_documents(doc_type: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Document)
    if doc_type:
        query = query.filter(Document.doc_type == doc_type)
    docs = query.all()
    return [{"id": str(d.id), "source_name": d.source_name, "doc_type": d.doc_type, "created_at": d.created_at} for d in docs]
