from fastapi import FastAPI
from app.api import auth, admin
from app.core.database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(title="RegTech Backend")

@app.get("/")
def root():
    print("Root endpoint accessed")
    return {"message": "Server is running"}

app.include_router(auth.router)
app.include_router(admin.router)
