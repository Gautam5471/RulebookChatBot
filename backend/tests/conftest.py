"""Shared pytest fixtures providing isolated SQLite DB, ChromaDB store, and FastAPI TestClient."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import Settings  # noqa: E402
from app.core.database import Base, create_db_engine, get_db  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models.db_models import AdminUser  # noqa: E402
from app.services.embeddings import EmbeddingService  # noqa: E402
from app.services.ingestion_service import ingest_document  # noqa: E402
from app.services.llm import LLMService  # noqa: E402
from app.services.rag_pipeline import RAGPipeline  # noqa: E402
from app.services.vector_store import VectorStoreService  # noqa: E402


@pytest.fixture(scope="session")
def sample_rulebook_bytes() -> bytes:
    path = REPO_ROOT / "sample_data" / "NovaPeak_Employee_Rulebook_2026_SAMPLE.pdf"
    return path.read_bytes()


@pytest.fixture(scope="session")
def sample_travel_docx_bytes() -> bytes:
    path = REPO_ROOT / "sample_data" / "NovaPeak_Travel_Expense_Policy_SAMPLE.docx"
    return path.read_bytes()


@pytest.fixture(scope="session")
def sample_contradiction_txt_bytes() -> bytes:
    path = REPO_ROOT / "sample_data" / "NovaPeak_WFH_Policy_Contradiction_Test_SAMPLE.txt"
    return path.read_bytes()


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    upload_dir = tmp_path / "uploads"
    chroma_dir = tmp_path / "chroma_db"
    db_file = tmp_path / "test_rulebook.db"
    return Settings(
        DATABASE_URL=f"sqlite:///{db_file}",
        UPLOAD_DIR=str(upload_dir),
        CHROMA_PERSIST_DIR=str(chroma_dir),
        LLM_PROVIDER="local_extractive",
        EMBEDDING_PROVIDER="local",
        JWT_SECRET_KEY="pytest-secret-key-do-not-use-in-prod",
        ADMIN_USERNAME="testadmin",
        ADMIN_PASSWORD="TestPassword!123",
        AUTO_SEED_SAMPLE_RULEBOOK=False,
        MAX_UPLOAD_SIZE_MB=2,
    )


@pytest.fixture()
def isolated_env(tmp_path: Path, test_settings: Settings, sample_rulebook_bytes: bytes):
    """Create isolated DB session, ChromaDB vector store, and RAGPipeline seeded with sample PDF."""
    engine = create_db_engine(test_settings.resolved_database_url)
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    emb_service = EmbeddingService(settings=test_settings)
    vector_store = VectorStoreService(
        settings=test_settings,
        embedding_service=emb_service,
        persist_dir=tmp_path / "chroma_db",
    )
    llm_service = LLMService(settings=test_settings)
    rag_pipeline = RAGPipeline(
        vector_store=vector_store,
        llm_service=llm_service,
        settings=test_settings,
    )

    db = TestingSessionLocal()
    try:
        db.add(
            AdminUser(
                username=test_settings.ADMIN_USERNAME,
                password_hash=hash_password(test_settings.ADMIN_PASSWORD),
            )
        )
        db.commit()

        ingest_document(
            db=db,
            vector_store=vector_store,
            filename="NovaPeak_Employee_Rulebook_2026_SAMPLE.pdf",
            content=sample_rulebook_bytes,
            access_level="public",
            is_sample=True,
            uploaded_by="system_seed",
            settings=test_settings,
        )

        yield {
            "settings": test_settings,
            "engine": engine,
            "SessionLocal": TestingSessionLocal,
            "db": db,
            "vector_store": vector_store,
            "llm_service": llm_service,
            "rag_pipeline": rag_pipeline,
        }
    finally:
        db.close()
        engine.dispose()


@pytest.fixture()
def client(isolated_env):
    """FastAPI TestClient backed by isolated SQLite + ChromaDB test state."""
    app = create_app()
    SessionLocal = isolated_env["SessionLocal"]

    def _override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    app.state.vector_store = isolated_env["vector_store"]
    app.state.rag_pipeline = isolated_env["rag_pipeline"]

    with TestClient(app) as tc:
        yield tc, isolated_env["settings"]


@pytest.fixture()
def admin_token(client) -> str:
    tc, settings = client
    resp = tc.post(
        "/api/auth/login",
        json={"username": settings.ADMIN_USERNAME, "password": settings.ADMIN_PASSWORD},
    )
    assert resp.status_code == 200
    return resp.json()["access_token"]
