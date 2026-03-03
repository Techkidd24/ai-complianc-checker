from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.models.domain import ComplianceIssue

router = APIRouter(prefix="/api/issues", tags=["issues"])

from typing import Optional

@router.get("/")
def list_issues(plan_document_id: Optional[str] = None, status: Optional[str] = None, db: Session = Depends(get_db)):
    from app.models.domain import ComplianceRun
    
    query = db.query(ComplianceIssue)
    if plan_document_id:
        query = query.join(ComplianceRun).filter(ComplianceRun.plan_document_id == plan_document_id)
    if status:
        query = query.filter(ComplianceIssue.status == status)
        
    issues = query.all()
    return issues

@router.put("/{issue_id}")
def update_issue(issue_id: str, new_status: str, db: Session = Depends(get_db)):
    issue = db.query(ComplianceIssue).filter(ComplianceIssue.id == issue_id).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
        
    issue.status = new_status
    db.commit()
    db.refresh(issue)
    
    return {"message": "Issue updated", "status": issue.status}
