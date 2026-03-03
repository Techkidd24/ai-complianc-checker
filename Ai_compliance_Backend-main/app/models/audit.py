import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    tenant_id = Column(UUID(as_uuid=True), nullable=True)
    user_id = Column(UUID(as_uuid=True), nullable=True)

    action = Column(String, nullable=False)  
    # Examples:
    # LOGIN_SUCCESS
    # LOGIN_FAILED
    # LOGIN_BLOCKED

    details = Column(String, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)