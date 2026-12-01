"""Tests for section-aware chunk creation, embeddings, and ChromaDB retrieval accuracy."""

from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.services.chunker import chunk_document
from app.services.document_processor import ExtractedDocument, ExtractedPage, extract_document
from app.services.embeddings import EmbeddingProviderError, EmbeddingService


def test_chunk_creation_preserves_metadata_and_bounds():
    long_text = (
        "Section 1: Attendance Rules\n"
        + " ".join(["Employees must check in before 10:00 AM daily."] * 35)
    )
    doc = ExtractedDocument(
        filename="attendance.txt",
        file_type="txt",
        page_count=1,
        pages=[ExtractedPage(page_number=3, text=long_text, primary_section="Section 1: Attendance Rules")],
    )
    chunks = chunk_document(
        extracted=doc,
        document_id="doc-xyz",
        access_level="public",
        chunk_size=400,
        chunk_overlap=80,
    )
    assert len(chunks) >= 3
    for idx, ch in enumerate(chunks):
        assert ch.chunk_index == idx
        assert ch.document_id == "doc-xyz"
        assert ch.document_name == "attendance.txt"
        assert ch.page_number == 3
        assert ch.section == "Section 1: Attendance Rules"
        assert ch.access_level == "public"
        assert 0 < ch.char_count <= 450


def test_local_embedding_generation_shape_and_consistency(test_settings: Settings):
    emb = EmbeddingService(settings=test_settings)
    vecs = emb.embed_documents(["Leave entitlement is 24 days.", "Dress code is business casual."])
    assert len(vecs) == 2
    assert len(vecs[0]) == 384
    assert len(vecs[1]) == 384

    q_vec = emb.embed_query("How many leaves do employees get?")
    assert len(q_vec) == 384


def test_gemini_embedding_error_handling_when_api_fails(monkeypatch, tmp_path):
    cfg = Settings(
        EMBEDDING_PROVIDER="gemini",
        GEMINI_API_KEY="fake-test-key",
        CHROMA_PERSIST_DIR=str(tmp_path / "chroma"),
    )
    emb = EmbeddingService(settings=cfg)

    class BrokenModels:
        def embed_content(self, **_kwargs):
            raise RuntimeError("Simulated 503 Gemini outage")

    monkeypatch.setattr(
        "app.services.embeddings.genai.Client",
        lambda api_key: SimpleNamespace(models=BrokenModels()),
    )

    with pytest.raises(EmbeddingProviderError, match="Gemini Embedding API error"):
        emb.embed_query("working hours")


@pytest.mark.parametrize(
    "query,expected_page,expected_section_substr",
    [
        ("How many leaves can an employee take?", 4, "Leave Entitlement"),
        ("What are the official working hours?", 2, "Office Timings"),
        ("What is the company's work-from-home policy?", 5, "Work From Home"),
        ("What happens if an employee arrives late?", 3, "Attendance and Punctuality"),
        ("What is the company's dress code?", 8, "Dress Code"),
    ],
)
def test_retrieval_accuracy_on_sample_rulebook(
    isolated_env, query: str, expected_page: int, expected_section_substr: str
):
    vs = isolated_env["vector_store"]
    results = vs.query(query, top_k=3, include_confidential=False)
    assert len(results) >= 1
    top = results[0]
    assert top.page_number == expected_page
    assert expected_section_substr in top.section
    assert top.relevance_score >= 0.45
