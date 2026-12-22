"""API & RAG pipeline tests for CampusRule AI."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CAMPUSRULE_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("CAMPUSRULE_UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


def test_health(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_sample_pdf_rag_flow(client: TestClient):
    # 1. Load sample handbook
    load_resp = client.post("/api/documents/load-sample")
    assert load_resp.status_code == 200
    doc = load_resp.json()
    assert doc["page_count"] == 3
    assert doc["chunk_count"] >= 3
    doc_id = doc["id"]

    # 2. Fetch raw PDF bytes
    pdf_resp = client.get(f"/api/documents/{doc_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-1.4")

    # 3. Query GPA policy (should cite Page 2)
    chat_resp = client.post(
        "/api/chat",
        json={"query": "What is the minimum cumulative GPA for Good Academic Standing?", "doc_ids": [doc_id]},
    )
    assert chat_resp.status_code == 200
    data = chat_resp.json()
    conv_id = data["conversation_id"]
    assistant = data["assistant_message"]
    assert "2.00" in assistant["content"]
    assert len(assistant["citations"]) >= 1
    assert any(c["page_number"] == 2 for c in assistant["citations"])

    # 4. Query Grade Appeal (should cite Page 3)
    appeal_resp = client.post(
        "/api/chat",
        json={
            "conversation_id": conv_id,
            "query": "How many business days do students have to file a grade appeal?",
            "doc_ids": [doc_id],
        },
    )
    assert appeal_resp.status_code == 200
    appeal_data = appeal_resp.json()["assistant_message"]
    assert any(c["page_number"] == 3 for c in appeal_data["citations"])

    # 5. Verify conversation persistence
    conv_resp = client.get(f"/api/conversations/{conv_id}")
    assert conv_resp.status_code == 200
    assert len(conv_resp.json()["messages"]) == 4

    # 6. Delete document
    del_resp = client.delete(f"/api/documents/{doc_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True
