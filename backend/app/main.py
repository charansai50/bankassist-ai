"""FastAPI entry point. Run from backend/ with: uvicorn app.main:app --reload"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config
from app.routes import chat, documents

app = FastAPI(
    title="BankAssist AI",
    description="RAG-powered banking assistant with grounded, cited answers.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.FRONTEND_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(documents.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model": config.ANTHROPIC_MODEL}
