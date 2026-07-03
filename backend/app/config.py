"""Central configuration, loaded from environment variables / .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env sitting next to the backend/ directory root
BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_ROOT / ".env")

LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq")  # "groq" (free, cloud), "ollama" (free, local), or "anthropic" (paid API)

ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.2")

GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

MONGODB_URI: str = os.getenv("MONGODB_URI", "")

CHROMA_DIR: str = str((BACKEND_ROOT / os.getenv("CHROMA_DIR", "./chroma_db")).resolve())
DOCS_DIR: str = str((BACKEND_ROOT / os.getenv("DOCS_DIR", "../data/documents")).resolve())

COLLECTION_NAME: str = "bank_docs"

# Retrieval settings
TOP_K: int = int(os.getenv("TOP_K", "5"))
CHUNK_WORDS: int = int(os.getenv("CHUNK_WORDS", "200"))
CHUNK_OVERLAP_WORDS: int = int(os.getenv("CHUNK_OVERLAP_WORDS", "40"))

# If the best retrieved chunk's cosine similarity is below this value,
# the bot declines to answer instead of guessing.
CONFIDENCE_THRESHOLD: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.25"))

# Frontend origin allowed by CORS
FRONTEND_ORIGIN: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
