"""Vector retrieval over the ChromaDB collection, with confidence scoring."""
from __future__ import annotations

from dataclasses import dataclass, field

from app import config
from app.rag.ingest import get_collection


@dataclass
class RetrievedChunk:
    text: str
    source: str
    section: str
    chunk_index: int
    similarity: float  # cosine similarity in [0, 1], higher is better


@dataclass
class RetrievalResult:
    chunks: list[RetrievedChunk] = field(default_factory=list)

    @property
    def best_similarity(self) -> float:
        return max((c.similarity for c in self.chunks), default=0.0)

    @property
    def is_confident(self) -> bool:
        """Guardrail: only answer when retrieval actually found something relevant."""
        return self.best_similarity >= config.CONFIDENCE_THRESHOLD


def retrieve(query: str, top_k: int = config.TOP_K) -> RetrievalResult:
    collection = get_collection()
    res = collection.query(
        query_texts=[query],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )

    chunks: list[RetrievedChunk] = []
    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    dists = res.get("distances", [[]])[0]

    for doc, meta, dist in zip(docs, metas, dists):
        chunks.append(
            RetrievedChunk(
                text=doc,
                source=str(meta.get("source", "unknown")),
                section=str(meta.get("section", "")),
                chunk_index=int(meta.get("chunk_index", 0)),
                similarity=round(1.0 - float(dist), 4),  # cosine distance -> similarity
            )
        )
    return RetrievalResult(chunks=chunks)
