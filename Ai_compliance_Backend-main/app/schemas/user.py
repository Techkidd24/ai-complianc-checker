from pydantic import BaseModel, EmailStr
from app.core.enums import UserRole
from app.models.user import User
from sqlalchemy.orm import Session
from app.core.security import hash_password



class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    tenant_id: str
    role: UserRole


from app.core.enums import UserRole, UserStatus

def register_user(
    db: Session,
    name: str,
    email: str,
    password: str,
    tenant_id: str,
    role: UserRole
):
    hashed = hash_password(password)

    # ADMIN auto approved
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