"""FastAPI application entrypoint, startup seeding, CORS, and health endpoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_admin import router as admin_router
from app.api.routes_auth import router as auth_router
from app.api.routes_chat import router as chat_router
from app.api.routes_documents import router as documents_router
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.security import hash_password
from app.models.db_models import AdminUser
from app.services.ingestion_service import seed_default_sample_rulebooks
from app.services.llm import LLMService
from app.services.rag_pipeline import RAGPipeline
from app.services.vector_store import VectorStoreService


def _ensure_default_admin() -> None:
    """Create configured administrator account on first boot if not present."""
    settings = get_settings()
    db = SessionLocal()
    try:
        existing = (
            db.query(AdminUser)
            .filter(AdminUser.username == settings.ADMIN_USERNAME)
            .first()
        )
        if not existing:
            db.add(
                AdminUser(
                    username=settings.ADMIN_USERNAME,
                    password_hash=hash_password(settings.ADMIN_PASSWORD),
                )
            )
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database schema, default admin user, ChromaDB, and sample rulebook."""
    settings = get_settings()
    init_db()
    _ensure_default_admin()

    vector_store = VectorStoreService(settings=settings)
    llm_service = LLMService(settings=settings)
    rag_pipeline = RAGPipeline(
        vector_store=vector_store,
        llm_service=llm_service,
        settings=settings,
    )

    app.state.vector_store = vector_store
    app.state.rag_pipeline = rag_pipeline

    if settings.AUTO_SEED_SAMPLE_RULEBOOK:
        db = SessionLocal()
        try:
            seed_default_sample_rulebooks(db=db, vector_store=vector_store, settings=settings)
        finally:
            db.close()

    yield


def create_app() -> FastAPI:
    """Construct and configure FastAPI instance."""
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        description="Retrieval-Augmented Generation (RAG) Company Rulebook & HR Policy Chatbot API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth_router)
    app.include_router(documents_router)
    app.include_router(chat_router)
    app.include_router(admin_router)

    @app.get("/api/health", tags=["Health"])
    def health_check():
        vs: VectorStoreService = app.state.vector_store
        rag: RAGPipeline = app.state.rag_pipeline
        return {
            "status": "ok",
            "app_name": settings.APP_NAME,
            "indexed_chunks": vs.count(),
            "llm_provider": rag.llm_service.provider_label,
            "embedding_provider": vs.embedding_service.provider,
            "embedding_model": vs.embedding_service.model_name,
            "api_key_configured": settings.is_gemini_configured or settings.is_openai_configured,
        }

    return app


app = create_app()
