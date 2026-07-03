"""Ingestion pipeline: load documents -> chunk -> embed -> store in ChromaDB.

Run from the backend/ directory:

    python -m app.rag.ingest

Supports .pdf, .md, and .txt files placed in data/documents/.
Uses ChromaDB's built-in default embedding function (a small ONNX
MiniLM model downloaded on first run), so no PyTorch install is needed.
"""
from __future__ import annotations

import re
from pathlib import Path

import chromadb
from pypdf import PdfReader

from app import config


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------
def load_text(path: Path) -> str:
    """Extract raw text from a supported document file."""
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if path.suffix.lower() in {".md", ".txt"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    raise ValueError(f"Unsupported file type: {path.suffix}")


# --------------------------------------------------------------------------
# Chunking
# --------------------------------------------------------------------------
def chunk_text(
    text: str,
    chunk_words: int = config.CHUNK_WORDS,
    overlap_words: int = config.CHUNK_OVERLAP_WORDS,
) -> list[str]:
    """Split text into overlapping chunks while preserving line structure.

    Lines are accumulated until the word budget is reached; the trailing
    lines (up to ``overlap_words``) are carried into the next chunk so fee
    tables and clauses stay intact across boundaries. Preserving newlines
    keeps markdown headings detectable for citation section labels.
    """
    lines = text.splitlines()
    chunks: list[str] = []
    current: list[str] = []
    current_words = 0

    def flush() -> None:
        joined = "\n".join(current).strip()
        if joined:
            chunks.append(joined)

    for line in lines:
        line_words = len(line.split())
        if current and current_words + line_words > chunk_words:
            flush()
            # carry trailing lines totalling ~overlap_words into the next chunk
            tail: list[str] = []
            tail_words = 0
            for prev in reversed(current):
                tail_words += len(prev.split())
                tail.insert(0, prev)
                if tail_words >= overlap_words:
                    break
            current = tail
            current_words = tail_words
        current.append(line)
        current_words += line_words

    flush()
    return chunks


def guess_section(chunk: str) -> str:
    """Best-effort section label: first markdown heading line in the chunk."""
    match = re.search(r"^#{1,4}\s+(.+)$", chunk, flags=re.MULTILINE)
    return match.group(1).strip()[:80] if match else ""


# --------------------------------------------------------------------------
# Ingestion
# --------------------------------------------------------------------------
def get_collection() -> chromadb.Collection:
    client = chromadb.PersistentClient(path=config.CHROMA_DIR)
    return client.get_or_create_collection(
        name=config.COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},  # so similarity = 1 - distance
    )


def ingest_directory(docs_dir: str | Path = config.DOCS_DIR) -> dict:
    docs_dir = Path(docs_dir)
    files = sorted(
        p for p in docs_dir.rglob("*") if p.suffix.lower() in {".pdf", ".md", ".txt"}
    )
    if not files:
        raise SystemExit(f"No .pdf/.md/.txt files found in {docs_dir}")

    collection = get_collection()

    total_chunks = 0
    for path in files:
        text = load_text(path)
        chunks = chunk_text(text)
        if not chunks:
            print(f"  ! Skipping empty document: {path.name}")
            continue

        ids = [f"{path.stem}-{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "source": path.name,
                "chunk_index": i,
                "section": guess_section(chunk),
            }
            for i, chunk in enumerate(chunks)
        ]
        # upsert makes re-ingestion idempotent
        collection.upsert(ids=ids, documents=chunks, metadatas=metadatas)
        total_chunks += len(chunks)
        print(f"  + {path.name}: {len(chunks)} chunks")

    summary = {"files": len(files), "chunks": total_chunks}
    print(f"\nIngested {summary['files']} files / {summary['chunks']} chunks "
          f"into '{config.COLLECTION_NAME}' at {config.CHROMA_DIR}")
    return summary


if __name__ == "__main__":
    print(f"Ingesting documents from {config.DOCS_DIR} ...")
    ingest_directory()
