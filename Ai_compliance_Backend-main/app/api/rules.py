from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.models.domain import Document, DocumentChunk, RuleCard
from compliance_rag.rules.rulecards import propose_rulecards_from_regulation

router = APIRouter(prefix="/api/rules", tags=["rules"])

@router.post("/extract/{document_id}")
def extract_rules(
    document_id: str,
    max_rules: int = 20,
    jurisdiction_hint: str = "",
    db: Session = Depends(get_db)
):
    # Fetch regulation chunks to pass to the RAG function
    doc = db.query(Document).filter(Document.id == document_id, Document.doc_type == "regulation").first()
    if not doc:
        raise HTTPException(status_code=404, detail="Regulation document not found")

    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).order_by(DocumentChunk.chunk_index).all()
    if not chunks:
        raise HTTPException(status_code=400, detail="No chunks found for this regulation. Has it been processed?")

    # Convert chunks to the dictionary format expected by propose_rulecards_from_regulation
    reg_index = {
        "doc_type": "regulation",
        "source_name": doc.source_name,
        "chunks": [
            {
                "chunk_id": str(c.id),
                "page": c.page,
                "section": c.section,
                "text": c.text,
                "embedding": c.embedding, # Note: some parts of the code might expect lists
            }
            for c in chunks
        ]
    }

    # Propose rulecards via LLM
    try:
        proposed_rules = propose_rulecards_from_regulation(
            reg_index=reg_index,
            max_rules=max_rules,
            jurisdiction_hint=jurisdiction_hint,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM Error during rule extraction: {str(e)}")

    # Save to the database
    saved_rules = []
    for r in proposed_rules:
        rc = RuleCard(
            document_id=doc.id,
            rule_id=r.get("rule_id"),
            requirement=r.get("requirement"),
            severity=r.get("severity"),
            effective_date=r.get("effective_date"),
            applicability=r.get("applicability"),
            citation_source=r.get("citation", {}).get("source_name", doc.source_name),
            citation_page=r.get("citation", {}).get("page"),
            citation_quote=r.get("citation", {}).get("quote"),
            check_type=r.get("check", {}).get("type", "llm_grounded")
        )
        db.add(rc)
        saved_rules.append(rc)
    
    db.commit()

    return {
        "message": f"Successfully extracted {len(saved_rules)} rules",
        "rules": [
            {
                "id": str(r.id),
                "rule_id": r.rule_id,
                "requirement": r.requirement,
                "severity": r.severity
            }
            for r in saved_rules
        ]
    }

@router.get("/")
def list_rules(db: Session = Depends(get_db)):
    rules = db.query(RuleCard).all()
    return [{"id": str(r.id), "rule_id": r.rule_id, "requirement": r.requirement, "severity": r.severity} for r in rules]
