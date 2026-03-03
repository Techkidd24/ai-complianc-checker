from sqlalchemy.orm import Session
from app.models.user import User
from app.models.audit import AuditLog
from app.models.tenant import Tenant
from app.core.enums import UserRole,UserStatus
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)


def create_tenant(db: Session, company_name: str):
    tenant = Tenant(company_name=company_name)
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


def register_user(
    db: Session,
    name: str,
    email: str,
    password: str,
    tenant_id: str,
    role: UserRole
):
    hashed = hash_password(password)

    status = UserStatus.APPROVED if role == UserRole.ADMIN else UserStatus.PENDING

    user = User(
        name=name,
        email=email,
        hashed_password=hashed,
        tenant_id=tenant_id,
        role=role,
        status=status
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def login_user(db: Session, email: str, password: str):
    user = db.query(User).filter(User.email == email).first()

    # Case 1: Email not found
    if not user:
        db.add(AuditLog(
            tenant_id=None,
            user_id=None,
            action="LOGIN_FAILED",
            details=f"Email not found: {email}"
        ))
        db.commit()
        return None

    # Case 2: Wrong password
    if not verify_password(password, user.hashed_password):
        db.add(AuditLog(
            tenant_id=user.tenant_id,
            user_id=user.id,
            action="LOGIN_FAILED",
            details="Wrong password"
        ))
        db.commit()
        return None

    # Case 3: Success
    db.add(AuditLog(
        tenant_id=user.tenant_id,
        user_id=user.id,
        action="LOGIN_SUCCESS",
        details="User logged in successfully"
    ))
    db.commit()

    token = create_access_token(
        user_id=str(user.id),
        tenant_id=str(user.tenant_id),
        role=user.role
    )

    return token

