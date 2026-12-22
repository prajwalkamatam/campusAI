"""PDF text extraction and semantic overlapping chunking."""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any

from pypdf import PdfReader


def normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_into_semantic_chunks(
    text: str,
    max_chars: int = 700,
    overlap_chars: int = 120,
) -> list[str]:
    """Split page text on paragraph/sentence boundaries with overlap."""
    cleaned = normalize_whitespace(text)
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    paragraphs = [p.strip() for p in cleaned.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= max_chars:
            current = f"{current}\n\n{para}".strip() if current else para
            continue

        if current:
            chunks.append(current)
            tail = current[-overlap_chars:].strip()
            current = f"{tail}\n\n{para}".strip() if tail else para
        else:
            current = para

        while len(current) > max_chars:
            split_at = current.rfind(". ", 0, max_chars)
            if split_at == -1:
                split_at = current.rfind(" ", 0, max_chars)
            if split_at == -1:
                split_at = max_chars
            else:
                split_at += 1
            piece = current[:split_at].strip()
            if piece:
                chunks.append(piece)
            remainder = current[max(0, split_at - overlap_chars) :].strip()
            if len(remainder) >= len(current):
                remainder = current[split_at:].strip()
            current = remainder

    if current:
        chunks.append(current)
    return chunks


def extract_pdf_chunks(
    pdf_path: Path,
    doc_id: str,
    doc_name: str,
) -> tuple[int, list[dict[str, Any]]]:
    """Extract text page-by-page from a PDF and return (page_count, chunks)."""
    reader = PdfReader(str(pdf_path))
    page_count = len(reader.pages)
    all_chunks: list[dict[str, Any]] = []
    chunk_counter = 0

    for page_idx, page in enumerate(reader.pages, start=1):
        raw_text = page.extract_text() or ""
        page_chunks = split_into_semantic_chunks(raw_text)
        for chunk_text in page_chunks:
            chunk_counter += 1
            all_chunks.append(
                {
                    "id": f"{doc_id}-c{chunk_counter}-{uuid.uuid4().hex[:6]}",
                    "doc_id": doc_id,
                    "doc_name": doc_name,
                    "page_number": page_idx,
                    "chunk_index": chunk_counter,
                    "text": chunk_text,
                }
            )
    return page_count, all_chunks
