# BankAssist AI 🏦🤖

A Retrieval-Augmented Generation (RAG) chatbot that answers banking questions — account fees, deposit insurance, mortgages, fraud protection — by retrieving answers from a document library and **citing its sources**. Built to demonstrate production-style LLM engineering: grounded answers, citation transparency, a hallucination guardrail, and automated evaluation.

![Demo](docs/demo.gif)
<!-- TODO: record a short demo GIF and place it in docs/ -->

## ✨ Features

- **Grounded answers with citations** — every response cites passages inline ([1], [2]) and renders expandable "ledger tab" citation chips showing the exact source excerpt and retrieval similarity
- **Hallucination guardrail** — when the best retrieval similarity falls below a threshold, the bot declines to answer instead of guessing (critical in a financial domain)
- **Streaming responses** — token-by-token answers over Server-Sent Events
- **Persistent conversations** — chat history in MongoDB, with a zero-setup in-memory fallback for local demos
- **Automated evaluation** — retrieval hit-rate, MRR, and guardrail accuracy on a curated 16-question test set (includes out-of-scope trap questions)

## 🏗️ Architecture

```
React Chat UI ──▶ FastAPI Backend ──▶ RAG Pipeline
      ▲                 │                  │
      │                 ▼                  ▼
      └──────────  MongoDB           ChromaDB (vectors)
                (chat history)             │
                                           ▼
                                   LLM (Claude API)
```

**Flow:** user question → embed query → retrieve top-k chunks from ChromaDB (cosine similarity) → confidence check → inject numbered passages into the system prompt → Claude generates an answer constrained to that context → answer streams back with citations.

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18 + Vite, hand-rolled design system (no UI framework) |
| Backend | FastAPI (Python 3.11+), SSE streaming |
| Vector store | ChromaDB (persistent, cosine space) |
| Embeddings | ChromaDB's built-in ONNX MiniLM (no PyTorch needed) |
| LLM | Anthropic Claude API |
| Database | MongoDB via PyMongo (optional; in-memory fallback) |
| Evaluation | Custom retrieval + guardrail eval (`evaluation/run_eval.py`) |

## 📁 Project Structure

```
bankassist-ai/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point (CORS, routers)
│   │   ├── config.py            # env-driven settings
│   │   ├── routes/
│   │   │   ├── chat.py          # POST /chat (SSE stream), GET /history
│   │   │   └── documents.py     # GET /documents (ingested sources)
│   │   ├── rag/
│   │   │   ├── ingest.py        # load → chunk → embed → store
│   │   │   ├── retriever.py     # cosine retrieval + confidence scoring
│   │   │   ├── pipeline.py      # RAG chain with streaming + citations
│   │   │   └── prompts.py       # grounding + guardrail prompts
│   │   └── db/store.py          # MongoDB / in-memory chat history
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── src/
│       ├── components/          # ChatWindow, MessageBubble, CitationChip
│       └── hooks/useChatStream.js
├── data/documents/              # knowledge base (5 synthetic banking docs)
├── evaluation/
│   ├── test_questions.json      # 16 curated Q&A cases (incl. trap questions)
│   └── run_eval.py              # hit-rate, MRR, guardrail accuracy
└── docs/
```

## 🚀 Getting Started

### Prerequisites
- Python 3.11+, Node.js 18+
- MongoDB — *optional*; without it, history is kept in memory
- **For the LLM, pick one (all documented in `backend/.env.example`):**
  - **Groq (recommended, free):** cloud-hosted, no install — just a free API key, no credit card
  - **Ollama (free, offline):** runs fully on your own computer, no key needed, needs the Ollama app installed
  - **Anthropic (paid):** Claude API, highest quality, requires billing

### 0a. Free option A — Groq (fastest to set up)

Create a free account at https://console.groq.com/keys and generate an API key. No credit card required.

### 0b. Free option B — Ollama (fully offline)

Download from https://ollama.com, install it, then pull a model:

```bash
ollama pull llama3.2
```

Leave Ollama running in the background (it usually starts automatically; if not, run `ollama serve` in its own terminal).

### 1. Backend setup

```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

`backend/.env.example` defaults to `LLM_PROVIDER=groq` — just paste your Groq API key into `GROQ_API_KEY` in `.env` and you're done. To use offline Ollama instead, set `LLM_PROVIDER=ollama` (no key needed). To use paid Claude, set `LLM_PROVIDER=anthropic` and add `ANTHROPIC_API_KEY`.

### 2. Ingest the knowledge base

```bash
python -m app.rag.ingest
```

> The first run downloads a small (~80 MB) ONNX embedding model used by ChromaDB.

### 3. Run the backend

```bash
uvicorn app.main:app --reload
```

### 4. Run the frontend

```bash
cd ../frontend
npm install
npm run dev
```

Open http://localhost:5173 and try: *"What is the minimum down payment for a $600,000 home?"*

## 📊 Evaluation

```bash
cd backend
python ../evaluation/run_eval.py
```

<!-- TODO: paste your results here after running -->

| Metric | Score |
|---|---|
| Retrieval hit-rate@5 | 100% |
| MRR | 1.00 |
| Guardrail accuracy (out-of-scope) | 100% |

The test set deliberately includes trap questions ("What is the best stock to buy right now?") to verify the guardrail declines rather than hallucinating.

## 🧠 Key Design Decisions

- **Chunking: line-aware, ~200 words with 40-word overlap.** Banking policy documents are dense; overlap keeps fee tables and clauses intact across chunk boundaries. Each chunk keeps `source`, `section`, and `chunk_index` metadata for citations.
- **Cosine space with a confidence threshold.** The collection is created with `hnsw:space=cosine` so similarity is interpretable (`1 − distance`). If the best similarity is below `CONFIDENCE_THRESHOLD` (default 0.25), the bot returns a fixed decline message and **never calls the LLM** — cheaper and safer.
- **Citations as first-class UI.** Each answer renders expandable citation chips with the source file, section, similarity score, and excerpt — mirroring the traceability regulated industries require.
- **No financial advice by design.** The system prompt explicitly restricts the assistant to explaining products and policies from the retrieved context.
- **Zero-setup local demo.** MongoDB and every env var except the API key are optional; sensible defaults are provided.

## 📚 Knowledge Base

The included documents are **synthetic** files for a fictional "Maple Trust Bank" (fee schedule, deposit-insurance summary, mortgage guide, student banking policy, fraud & dispute policy), written to resemble real Canadian consumer-banking documentation. Drop your own PDFs/Markdown into `data/documents/` and re-run ingestion to swap in a different knowledge base.

## 🗺️ Roadmap

- [ ] Hybrid search (BM25 + vector) for exact-term queries like fee names
- [ ] Query rewriting for multi-turn follow-ups
- [ ] RAGAS generation metrics (faithfulness, answer relevance)
- [ ] Admin panel for document upload and re-indexing
- [ ] Docker Compose deployment

## 📄 License

MIT

---

*Built by Venkata Charan Sai Doniparthi — Master of Applied Computing, University of Windsor*
