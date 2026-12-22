---
name: pdfjs-integration
description: >-
  Locally created project skill for integrating PDF.js (pdfjs-dist) in React and
  TypeScript applications. Use when implementing PDF rendering, worker setup,
  text layers, page navigation, zoom controls, or interactive RAG citation
  highlighting in the CampusRule AI PDF evidence panel.
---

# PDF.js Integration (Locally Created Skill)

> **Origin:** Locally created project skill for CampusRule AI based on official `pdfjs-dist` documentation and modern React/TypeScript integration patterns.

Use this skill when building or maintaining the resizable PDF evidence panel, document viewer, text selection layer, or interactive citation highlighting.

## 1. Worker Configuration

Always configure the PDF.js worker explicitly using a bundled asset URL rather than an external CDN so offline/sandboxed builds and CSP policies work reliably:

```ts
import * as pdfjsLib from "pdfjs-dist";
import pdfjsWorker from "pdfjs-dist/build/pdf.worker.min.mjs?url";

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfjsWorker;
```

- For Next.js App Router, dynamically import `pdfjs-dist` inside `useEffect` (client-only) to avoid `DOMMatrix is not defined` SSR errors.
- Always clean up loaded documents on unmount: `pdfDoc.destroy()`.

## 2. High-DPI Canvas Rendering & Task Cancellation

Render pages with `window.devicePixelRatio` scaling and cancel any in-flight `RenderTask` before re-rendering on zoom or resize:

```ts
const dpr = window.devicePixelRatio || 1;
const viewport = page.getViewport({ scale });

canvas.width = Math.floor(viewport.width * dpr);
canvas.height = Math.floor(viewport.height * dpr);
canvas.style.width = `${Math.floor(viewport.width)}px`;
canvas.style.height = `${Math.floor(viewport.height)}px`;

const context = canvas.getContext("2d");
if (!context) return;
context.setTransform(dpr, 0, 0, dpr, 0, 0);

const renderTask = page.render({ canvasContext: context, viewport });
await renderTask.promise;
```

- Store the active `renderTask` in a `useRef` and call `renderTaskRef.current?.cancel()` in the effect cleanup (ignoring `RenderingCancelledException`).

## 3. Text Layer for Selection & Accessibility

Enable the PDF.js text layer directly over the canvas so users can select, copy, and search text, and screen readers can access document content:

- Position a `<div className="textLayer" />` container with identical CSS dimensions (`viewport.width`, `viewport.height`) and `--scale-factor: scale` directly above the `<canvas>`.
- Use `pdfjsLib.TextLayer` (PDF.js v4+) with `textContentSource: page.streamTextContent()` and `container`, `viewport`.
- Ensure `user-select: text` is enabled on `.textLayer` spans and `pointer-events: none` is NOT set on the text layer.

## 4. Page Navigation & Virtualization

- For multi-page academic PDFs, virtualize page rendering (e.g., render only visible pages ± 1 buffer page via `IntersectionObserver`) while reserving placeholder heights from `page.getViewport({ scale })` to prevent layout shift (CLS).
- Expose imperative navigation (`scrollToPage(pageNumber, highlightRect?)`) so clicking a citation chip in chat smoothly scrolls to the target page and focuses the evidence panel.
- Support keyboard navigation (`ArrowUp`/`ArrowDown`, `PageUp`/`PageDown`, `+`/`-` zoom, `Home`/`End`).

## 5. Interactive RAG Citation Highlighting

Render an overlay layer (`pointer-events-none`) above the canvas/text layer to highlight cited passages:

- Store citation coordinates normalized to PDF page space `[x, y, width, height]` (or normalized `0..1` ratios) and transform them using `viewport.convertToViewportRectangle(...)` or scale multiplication.
- Highlight the active citation with an accessible accent border/fill (e.g., `#14B8A6` at low opacity with a crisp focus ring) and animate subtly (`150ms–200ms`, respecting `prefers-reduced-motion`).
- When a citation is clicked in the chat stream:
  1. Expand the PDF evidence panel if collapsed.
  2. Navigate to `citation.pageNumber`.
  3. Scroll the highlight bounding box into the center of the viewport.
  4. Apply an active pulse/ring state that distinguishes the selected citation from passive evidence highlights.
