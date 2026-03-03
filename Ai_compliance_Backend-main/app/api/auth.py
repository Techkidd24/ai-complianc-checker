from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.schemas.tenant import TenantCreate
from app.schemas.user import UserCreate
from app.schemas.auth import LoginRequest
from app.services.auth_service import (
    create_tenant,
    register_user,
    login_user
)

router = APIRouter(prefix="/auth", tags=["Auth"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/create-tenant")
def create_company(
    data: TenantCreate,
    db: Session = Depends(get_db)
):
    return create_tenant(db, data.company_name)



@router.post("/register")
def register(data: UserCreate, db: Session = Depends(get_db)):
    return register_user(
        db,
        data.name,
        data.email,
        data.password,
        data.tenant_id,
        data.role
    )

@router.post("/login")
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):
    token = login_user(db, data.email, data.password)

    if not token:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return {"access_token": token, "token_type": "bearer"}
