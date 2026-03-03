from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.audit import AuditLog
from app.api.deps import get_current_user
from app.api.deps import require_admin
from app.models.user import User
from app.core.enums import UserStatus

router = APIRouter(prefix="/admin", tags=["Admin"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/audit-logs")
def get_audit_logs(
    current_user=Depends(require_admin),
    db: Session = Depends(get_db)
):
    tenant_id = current_user["tenant_id"]

    logs = (
        db.query(AuditLog)
        .filter(AuditLog.tenant_id == tenant_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )

    return logs

@router.post("/approve-user/{user_id}")
def approve_user(
    user_id: str,
    current_user=Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.status = UserStatus.APPROVED
    db.commit()

    return {"message": "User approved successfully"}