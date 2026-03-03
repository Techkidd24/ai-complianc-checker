from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.services.compliance import run_compliance_check

router = APIRouter(prefix="/api/checks", tags=["checks"])

@router.post("/run/{plan_document_id}")
def run_checks(plan_document_id: str, db: Session = Depends(get_db)):
    # In a real app we'd get the user from auth
    result = run_compliance_check(db, plan_document_id, owner="Admin")
    return result
