# CampusRule AI — Project Agent Rules

These rules govern AI-assisted development in the CampusRule AI repository. Follow context-based skill activation: **only load skills relevant to the current task** and avoid loading unrelated skills.

## Design & Architecture Reference

- Follow [DESIGN.md](./DESIGN.md) as the single source of truth for CampusRule AI visual identity, color tokens, typography, layout structure, and component behavior.
- Do not fabricate academic data, statistics, or citations.

## Context-Based Skill Activation

### 1. UI/UX Planning & Design System
- Use **`ui-ux-pro-max`** for design planning, layout architecture, palette/typography decisions, and UX problem solving.
- Use **`responsive-design`** when designing or adapting layouts for desktop, tablet, and mobile viewports.

### 2. Frontend Implementation (React, Tailwind, shadcn/ui, Motion, PDF.js)
- Use **`frontend-design`** for interface implementation with intentional, minimalist academic SaaS aesthetics.
- Use **`vercel-react-best-practices`** and **`vercel-composition-patterns`** for React component architecture, hooks, state, and bundle/rendering performance.
- Use **`shadcn`** for reusable, accessible UI primitives and `components.json` workflows.
- Use **`tailwind-design-system`** for consistent Tailwind CSS utility usage, semantic tokens, and dark/light mode styling.
- Use **`motion-framer`** for subtle, purposeful micro-interactions and panel transitions (respecting `prefers-reduced-motion`).
- Use **`pdfjs-integration`** when implementing or modifying PDF rendering, text layers, page navigation, or interactive citation highlighting.

### 3. Frontend Reviews & Browser Verification
- Use **`web-design-guidelines`** for UI/UX audits and interface guideline compliance reviews.
- Use **`accessibility`** during all frontend reviews to verify WCAG 2.1 AA contrast, keyboard navigation, focus management, and ARIA semantics.
- Use **`webapp-testing`** for Playwright-based browser verification, screenshot capture, and interactive E2E checks.

### 4. Backend, RAG & LLM Engineering
- Use **`fastapi`** for Python FastAPI backend development, async endpoints, Pydantic validation, and dependency injection.
- Use **`rag-implementation`** for document ingestion, semantic chunking, embeddings, hybrid search (dense + BM25), reranking, vector databases, citation validation, and hallucination prevention.
- Use **`prompt-engineering-patterns`** for grounded LLM responses, structured outputs, and system prompt design.

## Scope Discipline

- Do not load backend/RAG skills when working purely on CSS/UI components.
- Do not load UI/animation skills when working purely on Python/FastAPI/RAG pipelines.
