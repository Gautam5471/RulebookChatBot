"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


def _resolve_env_file() -> str:
    """Return the first existing .env file path (backend/.env or repo root .env)."""
    for candidate in (BACKEND_DIR / ".env", PROJECT_ROOT / ".env"):
        if candidate.exists():
            return str(candidate)
    return str(PROJECT_ROOT / ".env")


class Settings(BaseSettings):
    """Central configuration validated via Pydantic settings."""

    model_config = SettingsConfigDict(
        env_file=_resolve_env_file(),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "RuleBook AI - Company Policy Assistant"
    APP_ENV: str = "development"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    DATABASE_URL: str = "sqlite:///./data/rulebook.db"
    CHROMA_PERSIST_DIR: str = "./data/chroma_db"
    UPLOAD_DIR: str = "./data/uploads"
    MAX_UPLOAD_SIZE_MB: int = Field(default=10, ge=1, le=100)

    CHUNK_SIZE: int = Field(default=850, ge=200, le=4000)
    CHUNK_OVERLAP: int = Field(default=150, ge=0, le=1000)
    RETRIEVAL_TOP_K: int = Field(default=6, ge=1, le=20)
    MIN_RELEVANCE_SCORE: float = Field(default=0.22, ge=0.0, le=1.0)

    LLM_PROVIDER: str = "auto"
    GEMINI_API_KEY: str = ""
    GEMINI_CHAT_MODEL: str = "gemini-2.5-flash"

    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    EMBEDDING_PROVIDER: str = "local"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    LOCAL_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    JWT_SECRET_KEY: str = "dev-only-change-before-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = Field(default=480, ge=5, le=10080)
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "Admin@Rulebook2026"

    AUTO_SEED_SAMPLE_RULEBOOK: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def chroma_path(self) -> Path:
        p = Path(self.CHROMA_PERSIST_DIR)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def resolved_database_url(self) -> str:
        url = self.DATABASE_URL
        if url.startswith("sqlite:///./"):
            rel = url.replace("sqlite:///./", "", 1)
            abs_db = (BACKEND_DIR / rel).resolve()
            abs_db.parent.mkdir(parents=True, exist_ok=True)
            return f"sqlite:///{abs_db}"
        return url

    @property
    def is_gemini_configured(self) -> bool:
        key = (self.GEMINI_API_KEY or "").strip()
        return bool(key) and key != "your_gemini_api_key_here"

    @property
    def is_openai_configured(self) -> bool:
        key = (self.OPENAI_API_KEY or "").strip()
        return bool(key) and key != "your_openai_api_key_here"

    @property
    def effective_llm_provider(self) -> str:
        mode = self.LLM_PROVIDER.lower().strip()
        if mode == "auto":
            if self.is_gemini_configured:
                return "gemini"
            if self.is_openai_configured:
                return "openai_compatible"
            return "local_extractive"
        return mode

    @property
    def effective_embedding_provider(self) -> str:
        mode = self.EMBEDDING_PROVIDER.lower().strip()
        if mode == "auto":
            return "gemini" if self.is_gemini_configured else "local"
        return mode


@lru_cache()
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
