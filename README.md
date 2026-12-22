# CampusRule AI

Minimalist, citation-first academic RAG workspace built with **FastAPI**, **Hybrid Search (BM25 + Vector Similarity + RRF Reranking)**, **React + TypeScript**, **Tailwind CSS v4**, and **PDF.js**.

## Features
- **PDF Ingestion & Semantic Chunking**: Page-aware extraction and overlapping chunking via `pypdf`.
- **Hybrid Retrieval & Reranking**: Combines `BM25Okapi` sparse retrieval with TF-IDF/trigram cosine similarity using Reciprocal Rank Fusion (RRF) and query-coverage reranking.
- **Grounded Answers & Citation Validation**: Strict `[n]` inline citation pruning/validation mapped directly to indexed chunks and page numbers (supports optional `OPENAI_API_KEY` or `GEMINI_API_KEY`, with deterministic extractive synthesis fallback out of the box).
- **Synchronized PDF.js Evidence Panel**: High-DPI canvas rendering, selectable `TextLayer`, zoom/page controls, resizable split pane, and click-to-jump citation chips.
- **Design System**: Follows [`DESIGN.md`](./DESIGN.md) (`#4F46E5`, `#14B8A6`, `Manrope`, `Inter`, `JetBrains Mono`, Light/Dark modes).

## Quick Start

### 1. Backend
```bash
cd backend
.venv/bin/uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm run dev
```

Open `http://127.0.0.1:5173`, click **Sample PDF** (or upload any academic PDF), and ask policy questions.

## Tests
```bash
PYTHONPATH=backend backend/.venv/bin/pytest -v backend/tests/test_api.py
npm --prefix frontend run build
```
