"""GET /documents — lists ingested source documents and chunk counts."""
from __future__ import annotations

from collections import Counter

from fastapi import APIRouter

from app.rag.ingest import get_collection

router = APIRouter()


@router.get("/documents")
def list_documents() -> dict:
    collection = get_collection()
    data = collection.get(include=["metadatas"])
    counts = Counter(m.get("source", "unknown") for m in data.get("metadatas", []))
    return {
        "total_chunks": sum(counts.values()),
        "documents": [
            {"source": source, "chunks": n} for source, n in sorted(counts.items())
        ],
    }
