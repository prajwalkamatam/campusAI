"""SQLite persistence layer for CampusRule AI."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "campusrule.db"


def get_db_path() -> Path:
    env_path = os.environ.get("CAMPUSRULE_DB_PATH")
    return Path(env_path) if env_path else DEFAULT_DB_PATH


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                filename TEXT NOT NULL,
                page_count INTEGER NOT NULL,
                chunk_count INTEGER NOT NULL DEFAULT 0,
                file_path TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chunks (
                id TEXT PRIMARY KEY,
                doc_id TEXT NOT NULL,
                doc_name TEXT NOT NULL,
                page_number INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL,
                text TEXT NOT NULL,
                FOREIGN KEY (doc_id) REFERENCES documents(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                citations_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );
            """
        )


def list_documents() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, filename, page_count, chunk_count, file_path, created_at "
            "FROM documents ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_document(doc_id: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, name, filename, page_count, chunk_count, file_path, created_at "
            "FROM documents WHERE id = ?",
            (doc_id,),
        ).fetchone()
        return dict(row) if row else None


def insert_document(doc: dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO documents (id, name, filename, page_count, chunk_count, file_path, created_at)
            VALUES (:id, :name, :filename, :page_count, :chunk_count, :file_path, :created_at)
            """,
            doc,
        )


def delete_document(doc_id: str) -> bool:
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        return cur.rowcount > 0


def insert_chunks(chunks: list[dict[str, Any]]) -> None:
    if not chunks:
        return
    with get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO chunks (id, doc_id, doc_name, page_number, chunk_index, text)
            VALUES (:id, :doc_id, :doc_name, :page_number, :chunk_index, :text)
            """,
            chunks,
        )


def get_chunks(doc_ids: list[str] | None = None) -> list[dict[str, Any]]:
    with get_connection() as conn:
        if doc_ids:
            placeholders = ",".join("?" for _ in doc_ids)
            rows = conn.execute(
                f"SELECT id, doc_id, doc_name, page_number, chunk_index, text "
                f"FROM chunks WHERE doc_id IN ({placeholders}) ORDER BY page_number, chunk_index",
                doc_ids,
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, doc_id, doc_name, page_number, chunk_index, text "
                "FROM chunks ORDER BY doc_id, page_number, chunk_index"
            ).fetchall()
        return [dict(r) for r in rows]


def list_conversations() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_conversation(conversation_id: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        conv = conn.execute(
            "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        if not conv:
            return None
        msgs = conn.execute(
            "SELECT id, conversation_id, role, content, citations_json, created_at "
            "FROM messages WHERE conversation_id = ? ORDER BY created_at ASC, rowid ASC",
            (conversation_id,),
        ).fetchall()
        result = dict(conv)
        result["messages"] = [
            {
                "id": m["id"],
                "conversation_id": m["conversation_id"],
                "role": m["role"],
                "content": m["content"],
                "citations": json.loads(m["citations_json"]),
                "created_at": m["created_at"],
            }
            for m in msgs
        ]
        return result


def create_conversation(conv_id: str, title: str, now_iso: str) -> dict[str, Any]:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (conv_id, title, now_iso, now_iso),
        )
    return {"id": conv_id, "title": title, "created_at": now_iso, "updated_at": now_iso, "messages": []}


def delete_conversation(conversation_id: str) -> bool:
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        return cur.rowcount > 0


def add_message(
    msg_id: str,
    conversation_id: str,
    role: str,
    content: str,
    citations: list[dict[str, Any]],
    now_iso: str,
) -> dict[str, Any]:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO messages (id, conversation_id, role, content, citations_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (msg_id, conversation_id, role, content, json.dumps(citations), now_iso),
        )
        conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now_iso, conversation_id),
        )
    return {
        "id": msg_id,
        "conversation_id": conversation_id,
        "role": role,
        "content": content,
        "citations": citations,
        "created_at": now_iso,
    }
