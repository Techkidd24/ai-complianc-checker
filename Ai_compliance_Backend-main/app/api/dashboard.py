from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.api.deps import get_db
from app.models.domain import Document, ComplianceIssue, ComplianceRun

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

@router.get("/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    # Total Plans
    total_plans = db.query(Document).filter(Document.doc_type == "plan").count()
    
    # Open Issues by Severity
    open_issues = db.query(
        ComplianceIssue.severity, func.count(ComplianceIssue.id)
    ).filter(
        ComplianceIssue.status == "Open"
    ).group_by(ComplianceIssue.severity).all()
    
    issues_by_severity = {severity: count for severity, count in open_issues}
    
    # Last Checked Date
    last_run = db.query(ComplianceRun).order_by(ComplianceRun.run_timestamp.desc()).first()
    last_checked_date = last_run.run_timestamp.isoformat() if last_run else None

    # Compliance Status by Plan
    # Only getting latest run for each plan
    latest_runs = db.query(
        ComplianceRun.plan_document_id,
        func.max(ComplianceRun.run_timestamp).label('max_timestamp')
    ).group_by(ComplianceRun.plan_document_id).subquery()

    plan_statuses = db.query(
        Document.source_name,
        ComplianceRun.pass_count,
        ComplianceRun.fail_count,
        ComplianceRun.needs_review_count
    ).join(
        ComplianceRun, Document.id == ComplianceRun.plan_document_id
    ).join(
        latest_runs, 
        (ComplianceRun.plan_document_id == latest_runs.c.plan_document_id) & 
        (ComplianceRun.run_timestamp == latest_runs.c.max_timestamp)
    ).all()

    return {
        "overview": {
            "total_plans": total_plans,
            "open_issues_by_severity": issues_by_severity,
            "last_checked_date": last_checked_date
        },
        "plan_status": [
            {
                "plan_name": p.source_name,
                "pass": p.pass_count,
                "fail": p.fail_count,
                "needs_review": p.needs_review_count
            }
            for p in plan_statuses
        ]
    }
