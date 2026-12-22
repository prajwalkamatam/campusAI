# CampusRule AI — Implementation Plan

## Vision
CampusRule AI is a minimalist, citation-first academic RAG workspace that lets students, faculty, and researchers upload university handbooks, syllabi, and policy PDFs, ask natural-language questions, and verify every answer against the exact cited PDF page in a synchronized evidence viewer.

## Phases
1. **Phase 1 — Backend Core & Hybrid RAG Pipeline (`backend/`)**
   - FastAPI application with lifespan-managed SQLite persistence (`campusrule.db`)
   - PDF ingestion & page-aware semantic chunking (`pypdf`)
   - Bundled real multi-page sample PDF generator (`CampusRule_Academic_Handbook_2026.pdf`)
   - Hybrid retrieval (BM25 + dense/vector similarity with Reciprocal Rank Fusion & reranking)
   - Grounded synthesis with strict `[n]` citation validation (supporting optional `OPENAI_API_KEY` / `GEMINI_API_KEY` or deterministic local extractive synthesis)
   - Unit & API integration tests (`pytest`)
2. **Phase 2 — Frontend Workspace & Design System (`frontend/`)**
   - React + Vite + TypeScript + Tailwind CSS v4 + Lucide React + Motion
   - `DESIGN.md` tokens (`#4F46E5`, `#14B8A6`, `#0B0F19`, `#151B2B`, `#F8FAFC`, `#FFFFFF`, `Manrope`, `Inter`, `JetBrains Mono`)
   - Dark / Light mode toggle, collapsible navigation sidebar, conversation & document management
   - Professional chat interface with GFM markdown/tables, interactive citation chips, skeleton loaders, and empty states
3. **Phase 3 — PDF.js Evidence Panel & Interactive Citation Sync**
   - Bundled `pdfjs-dist` worker, high-DPI canvas rendering with `RenderTask` cancellation, selectable `TextLayer`
   - Resizable split-pane separator (`role="separator"` + keyboard resize)
   - Page navigation, zoom controls, and synchronized citation passage highlight + auto-scroll
4. **Phase 4 — Verification, Accessibility & Browser Testing**
   - Backend `pytest` suite
   - Frontend production build (`npm run build`) & TypeScript check
   - Live Playwright browser verification (desktop & mobile viewports, dark/light mode, sample PDF load, RAG query, citation chip click -> PDF page jump, console/network error checks)
