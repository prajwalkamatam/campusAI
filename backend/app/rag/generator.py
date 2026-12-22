"""Grounded answer synthesis with strict citation validation."""

from __future__ import annotations

import os
import re
from typing import Any

import httpx

SYSTEM_PROMPT = """You are CampusRule AI, an academic policy and document assistant.
Answer the user's question ONLY using the provided source excerpts.
Rules:
1. Cite every factual claim inline using bracketed numbers like [1] or [2] corresponding to the source excerpt numbers.
2. Never invent citations, statistics, section numbers, or facts not present in the excerpts.
3. If the excerpts do not contain enough information to answer, clearly state what is missing.
4. Format responses cleanly with Markdown headings, bullet points, or tables when comparing rules."""


def _format_context(chunks: list[dict[str, Any]]) -> str:
    blocks = []
    for idx, c in enumerate(chunks, start=1):
        blocks.append(
            f"[{idx}] Document: {c['doc_name']} | Page {c['page_number']}\n{c['text']}"
        )
    return "\n\n".join(blocks)


def validate_and_prune_citations(
    answer: str,
    retrieved_chunks: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    """Ensure every [n] marker in the answer maps to a valid retrieved chunk."""
    valid_indices = {i for i in range(1, len(retrieved_chunks) + 1)}

    def _replace(match: re.Match[str]) -> str:
        num = int(match.group(1))
        return match.group(0) if num in valid_indices else ""

    cleaned_answer = re.sub(r"\[(\d+)\]", _replace, answer)
    cleaned_answer = re.sub(r"[ \t]{2,}", " ", cleaned_answer).strip()

    used_nums = []
    for m in re.finditer(r"\[(\d+)\]", cleaned_answer):
        n = int(m.group(1))
        if n in valid_indices and n not in used_nums:
            used_nums.append(n)

    if not used_nums and retrieved_chunks:
        used_nums = [1]

    citations: list[dict[str, Any]] = []
    for n in used_nums:
        chunk = retrieved_chunks[n - 1]
        excerpt = chunk["text"].strip()
        if len(excerpt) > 260:
            excerpt = excerpt[:257].rstrip() + "..."
        citations.append(
            {
                "index": n,
                "chunk_id": chunk["id"],
                "doc_id": chunk["doc_id"],
                "doc_name": chunk["doc_name"],
                "page_number": chunk["page_number"],
                "excerpt": excerpt,
                "score": chunk.get("score", 0.0),
            }
        )
    return cleaned_answer, citations


async def _call_openai(query: str, chunks: list[dict[str, Any]], api_key: str) -> str | None:
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": 0.1,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Sources:\n{_format_context(chunks)}\n\nQuestion: {query}",
            },
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json=payload,
            )
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"]
    except Exception:
        return None
    return None


async def _call_gemini(query: str, chunks: list[dict[str, Any]], api_key: str) -> str | None:
    model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": f"{SYSTEM_PROMPT}\n\nSources:\n{_format_context(chunks)}\n\nQuestion: {query}"
                    }
                ]
            }
        ],
        "generationConfig": {"temperature": 0.1},
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return None
    return None


def _extractive_grounded_synthesis(query: str, chunks: list[dict[str, Any]]) -> str:
    """Deterministic, zero-hallucination grounded synthesis from retrieved chunks."""
    if not chunks:
        return (
            "No matching passages were found in the indexed documents for your question. "
            "Try uploading a relevant PDF or rephrasing your query."
        )

    query_terms = {
        w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2
    }

    lines: list[str] = ["Based on the indexed campus documents:\n"]
    for idx, chunk in enumerate(chunks[:3], start=1):
        sentences = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+|\n+", chunk["text"])
            if len(s.strip()) > 15
        ]
        if not sentences:
            sentences = [chunk["text"].strip()]

        # Rank sentences by overlap with query terms
        ranked = sorted(
            sentences,
            key=lambda s: sum(1 for t in query_terms if t in s.lower()),
            reverse=True,
        )
        selected = ranked[:2]
        summary_text = " ".join(selected)
        lines.append(
            f"- **{chunk['doc_name']} (p. {chunk['page_number']})**: {summary_text} [{idx}]"
        )

    lines.append(
        "\nClick any citation chip above to jump directly to the verified source page in the PDF evidence panel."
    )
    return "\n".join(lines)


async def generate_grounded_answer(
    query: str,
    retrieved_chunks: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    """Generate a grounded answer and validate all citations against retrieved chunks."""
    if not retrieved_chunks:
        return (
            "I could not find relevant evidence in the currently selected documents to answer this question. "
            "Please upload a relevant PDF or select another document.",
            [],
        )

    raw_answer: str | None = None
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()

    if openai_key:
        raw_answer = await _call_openai(query, retrieved_chunks, openai_key)
    elif gemini_key:
        raw_answer = await _call_gemini(query, retrieved_chunks, gemini_key)

    if not raw_answer:
        raw_answer = _extractive_grounded_synthesis(query, retrieved_chunks)

    return validate_and_prune_citations(raw_answer, retrieved_chunks)
