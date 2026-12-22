"""CampusRule AI — FastAPI backend entrypoint."""

from __future__ import annotations

import os
import shutil
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import db
from .rag.generator import generate_grounded_answer
from .rag.ingestion import extract_pdf_chunks
from .rag.retriever import retrieve_and_rerank
from .rag.sample_pdf import ensure_sample_pdf

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = Path(os.environ.get("CAMPUSRULE_UPLOAD_DIR", str(BASE_DIR / "uploads")))
SAMPLE_DIR = BASE_DIR / "sample_docs"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@asynccontextmanager
async def lifespan(_: FastAPI):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    db.init_db()
    ensure_sample_pdf(SAMPLE_DIR)
    yield


app = FastAPI(
    title="CampusRule AI API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CitationOut(BaseModel):
    index: int
    chunk_id: str
    doc_id: str
    doc_name: str
    page_number: int
    excerpt: str
    score: float


class DocumentOut(BaseModel):
    id: str
    name: str
    filename: str
    page_count: int
    chunk_count: int
    created_at: str


class CreateConversationIn(BaseModel):
    title: str = Field(default="New Research Session", min_length=1, max_length=120)


class ConversationSummaryOut(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str


class MessageOut(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    citations: list[CitationOut]
    created_at: str


class ConversationDetailOut(ConversationSummaryOut):
    messages: list[MessageOut]


class ChatRequestIn(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = None
    doc_ids: list[str] | None = None
    top_k: int = Field(default=5, ge=1, le=10)


class ChatResponseOut(BaseModel):
    conversation_id: str
    user_message: MessageOut
    assistant_message: MessageOut


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "CampusRule AI"}


@app.get("/api/documents", response_model=list[DocumentOut])
def get_documents() -> list[dict[str, Any]]:
    return db.list_documents()


def _index_pdf_file(source_path: Path, display_name: str, filename: str) -> dict[str, Any]:
    doc_id = uuid.uuid4().hex[:12]
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = UPLOAD_DIR / f"{doc_id}_{filename}"
    shutil.copy2(source_path, dest_path)

    page_count, chunks = extract_pdf_chunks(dest_path, doc_id, display_name)
    if page_count == 0 or not chunks:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="PDF contains no extractable text.")

    doc_record = {
        "id": doc_id,
        "name": display_name,
        "filename": filename,
        "page_count": page_count,
        "chunk_count": len(chunks),
        "file_path": str(dest_path),
        "created_at": _now_iso(),
    }
    db.insert_document(doc_record)
    db.insert_chunks(chunks)
    return doc_record


@app.post("/api/documents/upload", response_model=DocumentOut)
async def upload_document(file: Annotated[UploadFile, File(...)]) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    safe_name = Path(file.filename).name
    tmp_path = UPLOAD_DIR / f"tmp_{uuid.uuid4().hex}_{safe_name}"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        tmp_path.write_bytes(content)
        display_name = Path(safe_name).stem.replace("_", " ")
        return _index_pdf_file(tmp_path, display_name, safe_name)
    finally:
        tmp_path.unlink(missing_ok=True)


@app.post("/api/documents/load-sample", response_model=DocumentOut)
def load_sample_document() -> dict[str, Any]:
    existing = db.list_documents()
    for doc in existing:
        if doc["filename"] == "CampusRule_Academic_Handbook_2026.pdf":
            return doc

    sample_path = ensure_sample_pdf(SAMPLE_DIR)
    return _index_pdf_file(
        sample_path,
        "CampusRule Academic Handbook 2026",
        "CampusRule_Academic_Handbook_2026.pdf",
    )


@app.get("/api/documents/{doc_id}/pdf")
def get_document_pdf(doc_id: str) -> FileResponse:
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    file_path = Path(doc["file_path"])
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="PDF file missing on disk.")
    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=doc["filename"],
    )


@app.delete("/api/documents/{doc_id}")
def remove_document(doc_id: str) -> dict[str, bool]:
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    file_path = Path(doc["file_path"])
    deleted = db.delete_document(doc_id)
    file_path.unlink(missing_ok=True)
    return {"deleted": deleted}


@app.get("/api/conversations", response_model=list[ConversationSummaryOut])
def get_conversations() -> list[dict[str, Any]]:
    return db.list_conversations()


@app.post("/api/conversations", response_model=ConversationDetailOut)
def create_conversation(body: CreateConversationIn) -> dict[str, Any]:
    conv_id = uuid.uuid4().hex[:12]
    return db.create_conversation(conv_id, body.title.strip(), _now_iso())


@app.get("/api/conversations/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation_detail(conversation_id: str) -> dict[str, Any]:
    conv = db.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conv


@app.delete("/api/conversations/{conversation_id}")
def remove_conversation(conversation_id: str) -> dict[str, bool]:
    deleted = db.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"deleted": True}


@app.post("/api/chat", response_model=ChatResponseOut)
async def chat_endpoint(body: ChatRequestIn) -> dict[str, Any]:
    conv_id = body.conversation_id
    if conv_id:
        existing_conv = db.get_conversation(conv_id)
        if not existing_conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        title = body.query.strip()[:48] + ("..." if len(body.query.strip()) > 48 else "")
        conv_id = uuid.uuid4().hex[:12]
        db.create_conversation(conv_id, title or "New Research Session", _now_iso())

    user_msg = db.add_message(
        msg_id=uuid.uuid4().hex[:12],
        conversation_id=conv_id,
        role="user",
        content=body.query.strip(),
        citations=[],
        now_iso=_now_iso(),
    )

    chunks = db.get_chunks(body.doc_ids if body.doc_ids else None)
    retrieved = retrieve_and_rerank(body.query, chunks, top_k=body.top_k)
    answer_text, citations = await generate_grounded_answer(body.query, retrieved)

    assistant_msg = db.add_message(
        msg_id=uuid.uuid4().hex[:12],
        conversation_id=conv_id,
        role="assistant",
        content=answer_text,
        citations=citations,
        now_iso=_now_iso(),
    )

    return {
        "conversation_id": conv_id,
        "user_message": user_msg,
        "assistant_message": assistant_msg,
    }
