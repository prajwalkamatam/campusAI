"""Hybrid retrieval (BM25 + dense/lexical vector similarity) with RRF & reranking."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "has", "he", "in", "is", "it", "its", "of", "on", "or", "that",
    "the", "to", "was", "were", "will", "with", "what", "when", "where",
    "who", "how", "can", "do", "does", "may", "must", "should",
}


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def _char_trigrams(text: str) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text.lower()).strip()
    if len(cleaned) < 3:
        return [cleaned] if cleaned else []
    return [cleaned[i : i + 3] for i in range(len(cleaned) - 2)]


def _build_tfidf_matrix(docs: list[str], query: str) -> tuple[np.ndarray, np.ndarray]:
    """Build normalized TF-IDF vectors over words + char trigrams for semantic similarity."""
    doc_terms = [tokenize(d) + _char_trigrams(d) for d in docs]
    query_terms = tokenize(query) + _char_trigrams(query)

    df: Counter[str] = Counter()
    for terms in doc_terms:
        for t in set(terms):
            df[t] += 1

    vocab = {t: i for i, t in enumerate(df.keys())}
    n_docs = len(docs)
    idf = np.zeros(len(vocab), dtype=np.float32)
    for t, idx in vocab.items():
        idf[idx] = math.log((1.0 + n_docs) / (1.0 + df[t])) + 1.0

    def vectorize(terms: list[str]) -> np.ndarray:
        vec = np.zeros(len(vocab), dtype=np.float32)
        if not terms or not vocab:
            return vec
        counts = Counter(terms)
        for t, cnt in counts.items():
            idx = vocab.get(t)
            if idx is not None:
                vec[idx] = (1.0 + math.log(cnt)) * idf[idx]
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec

    doc_matrix = np.vstack([vectorize(terms) for terms in doc_terms]) if docs else np.zeros((0, len(vocab)))
    query_vec = vectorize(query_terms)
    return doc_matrix, query_vec


def retrieve_and_rerank(
    query: str,
    chunks: list[dict[str, Any]],
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Run hybrid BM25 + semantic TF-IDF retrieval, fuse with RRF, and rerank."""
    if not chunks or not query.strip():
        return []

    corpus_tokens = [tokenize(c["text"]) for c in chunks]
    # Guard against empty token lists for BM25
    safe_corpus = [toks if toks else ["empty"] for toks in corpus_tokens]
    bm25 = BM25Okapi(safe_corpus)
    query_tokens = tokenize(query)
    bm25_scores = bm25.get_scores(query_tokens) if query_tokens else np.zeros(len(chunks))

    doc_matrix, query_vec = _build_tfidf_matrix([c["text"] for c in chunks], query)
    dense_scores = doc_matrix @ query_vec if doc_matrix.size > 0 else np.zeros(len(chunks))

    bm25_ranks = np.argsort(-bm25_scores)
    dense_ranks = np.argsort(-dense_scores)

    bm25_rank_pos = {int(idx): rank + 1 for rank, idx in enumerate(bm25_ranks)}
    dense_rank_pos = {int(idx): rank + 1 for rank, idx in enumerate(dense_ranks)}

    rrf_k = 60.0
    query_lower = query.lower().strip()
    query_token_set = set(query_tokens)

    scored: list[dict[str, Any]] = []
    for idx, chunk in enumerate(chunks):
        rrf = (1.0 / (rrf_k + bm25_rank_pos[idx])) + (1.0 / (rrf_k + dense_rank_pos[idx]))

        # Reranking signals: exact phrase boost + query term coverage
        text_lower = chunk["text"].lower()
        phrase_boost = 0.015 if len(query_lower) > 5 and query_lower in text_lower else 0.0
        chunk_token_set = set(corpus_tokens[idx])
        coverage = (
            len(query_token_set & chunk_token_set) / max(1, len(query_token_set))
            if query_token_set
            else 0.0
        )

        combined_score = float(rrf + phrase_boost + 0.02 * coverage + 0.01 * float(dense_scores[idx]))
        if bm25_scores[idx] <= 0 and dense_scores[idx] <= 0.02 and coverage == 0:
            continue

        item = dict(chunk)
        item["score"] = round(combined_score, 4)
        item["bm25_score"] = round(float(bm25_scores[idx]), 4)
        item["semantic_score"] = round(float(dense_scores[idx]), 4)
        scored.append(item)

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k]
