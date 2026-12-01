"""End-to-end FastAPI API integration tests for chat, uploads, auth, admin dashboard, and errors."""

from app.services.llm import LLMProviderError


def test_health_and_public_documents_list(client):
    tc, _ = client
    health = tc.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["indexed_chunks"] > 0

    docs = tc.get("/api/documents")
    assert docs.status_code == 200
    assert len(docs.json()) == 1
    assert docs.json()[0]["filename"] == "NovaPeak_Employee_Rulebook_2026_SAMPLE.pdf"


def test_admin_auth_guards_protected_routes(client):
    tc, settings = client

    # Unauthenticated upload/delete/stats must fail with 401
    unauth_upload = tc.post(
        "/api/documents/upload",
        files={"file": ("policy.txt", b"Section 1: Test\nPolicy content.", "text/plain")},
    )
    assert unauth_upload.status_code == 401

    unauth_stats = tc.get("/api/admin/stats")
    assert unauth_stats.status_code == 401

    bad_login = tc.post(
        "/api/auth/login",
        json={"username": settings.ADMIN_USERNAME, "password": "wrong-password"},
    )
    assert bad_login.status_code == 401


def test_upload_chat_inspect_and_delete_lifecycle(client, admin_token: str, sample_travel_docx_bytes: bytes):
    tc, _ = client
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Upload DOCX as admin
    upload_res = tc.post(
        "/api/documents/upload",
        headers=headers,
        files={
            "file": (
                "NovaPeak_Travel_Expense_Policy_SAMPLE.docx",
                sample_travel_docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"access_level": "public"},
    )
    assert upload_res.status_code == 201
    uploaded_doc = upload_res.json()["document"]
    doc_id = uploaded_doc["id"]
    assert uploaded_doc["file_type"] == "docx"
    assert uploaded_doc["chunk_count"] >= 1

    # Query newly indexed DOCX immediately via /api/chat
    chat_res = tc.post(
        "/api/chat",
        json={"question": "What is the annual Learning and Conference Budget?"},
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert "1,200" in chat_data["answer"]
    assert any(c["document_id"] == doc_id for c in chat_data["citations"])
    conv_id = chat_data["conversation_id"]

    # Follow-up in same conversation + history retrieval
    conv_detail = tc.get(f"/api/conversations/{conv_id}")
    assert conv_detail.status_code == 200
    assert len(conv_detail.json()["messages"]) == 2

    # Inspect chunks in admin route
    detail_res = tc.get(f"/api/documents/{doc_id}", headers=headers)
    assert detail_res.status_code == 200
    assert len(detail_res.json()["chunks"]) == uploaded_doc["chunk_count"]

    # Check admin dashboard telemetry
    stats_res = tc.get("/api/admin/stats", headers=headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_documents"] == 2
    assert stats["total_questions_asked"] >= 1
    assert stats["knowledge_base"]["status"] == "healthy"

    # Delete document & verify purge
    del_res = tc.delete(f"/api/documents/{doc_id}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["removed_chunks"] == uploaded_doc["chunk_count"]

    not_found_doc = tc.get(f"/api/documents/{doc_id}", headers=headers)
    assert not_found_doc.status_code == 404

    # Clear conversation
    clear_res = tc.delete(f"/api/conversations/{conv_id}")
    assert clear_res.status_code == 200


def test_api_error_handling_for_bad_uploads_and_llm_failure(client, admin_token: str, monkeypatch):
    tc, _ = client
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Reject bad extension
    bad_ext = tc.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("script.py", b"print('hi')", "text/x-python")},
    )
    assert bad_ext.status_code == 400

    # Reject empty question
    empty_q = tc.post("/api/chat", json={"question": "   "})
    assert empty_q.status_code == 422

    # Reject unknown conversation
    missing_conv = tc.get("/api/conversations/nonexistent-id")
    assert missing_conv.status_code == 404

    # Simulate external LLM API outage -> graceful 502 without leaking secrets
    def _boom(*_args, **_kwargs):
        raise LLMProviderError("Upstream provider timed out")

    monkeypatch.setattr(tc.app.state.rag_pipeline.llm_service, "generate_rag_answer", _boom)
    err_chat = tc.post("/api/chat", json={"question": "What is the dress code?"})
    assert err_chat.status_code == 502
    assert "temporarily unavailable" in err_chat.json()["detail"].lower()
