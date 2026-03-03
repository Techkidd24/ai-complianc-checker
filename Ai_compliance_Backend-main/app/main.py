from fastapi import FastAPI
from app.api import auth, admin, documents, rules, checks, issues, dashboard
from sqlalchemy import create_engine, text
from app.core.database import Base, engine
from app.models import domain # Import models here for Base.metadata.create_all

with engine.connect() as conn:
    conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
    conn.commit()

Base.metadata.create_all(bind=engine)

app = FastAPI(title="RegTech Backend")

@app.get("/")
def root():
    print("Root endpoint accessed")
    return {"message": "Server is running"}

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(documents.router)
app.include_router(rules.router)
app.include_router(checks.router)
app.include_router(issues.router)
app.include_router(dashboard.router)
