from fastapi import FastAPI
from app.db import engine
from app.models import SQLModel
from app.routers import projects, categories, transactions

app = FastAPI(title="Project Finance API")

@app.on_event("startup")
def on_startup():
    SQLModel.metadata.create_all(engine)

# Routers
app.include_router(projects.router)
app.include_router(categories.router)
app.include_router(transactions.router)

@app.get("/health")
def health_check():
    return {"status": "ok"}
