"""Embedding generation abstraction supporting Gemini Embedding API and local ONNX/MiniLM."""

from __future__ import annotations

import logging
from threading import Lock
from typing import List

from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from google import genai
from google.genai import types

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class EmbeddingProviderError(RuntimeError):
    """Raised when an embedding backend fails to produce vectors."""


class EmbeddingService:
    """Unified interface for generating document and query embeddings."""

    _local_fn_lock = Lock()
    _local_fn_instance = None

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.provider = self.settings.effective_embedding_provider
        if self.provider == "gemini" and not self.settings.is_gemini_configured:
            raise EmbeddingProviderError(
                "EMBEDDING_PROVIDER is set to 'gemini' but GEMINI_API_KEY is missing."
            )

    @property
    def model_name(self) -> str:
        if self.provider == "gemini":
            return self.settings.GEMINI_EMBEDDING_MODEL
        return self.settings.LOCAL_EMBEDDING_MODEL

    @property
    def collection_name(self) -> str:
        safe_model = self.model_name.replace("/", "_").replace("-", "_").replace(".", "_")
        return f"rulebook_{self.provider}_{safe_model}"[:63]

    @classmethod
    def _get_local_ef(cls):
        with cls._local_fn_lock:
            if cls._local_fn_instance is None:
                cls._local_fn_instance = DefaultEmbeddingFunction()
            return cls._local_fn_instance

    def _embed_local(self, texts: List[str]) -> List[List[float]]:
        ef = self._get_local_ef()
        vectors = ef(texts)
        return [[float(x) for x in vec] for vec in vectors]

    def _embed_gemini(self, texts: List[str], task_type: str) -> List[List[float]]:
        client = genai.Client(api_key=self.settings.GEMINI_API_KEY)
        vectors: List[List[float]] = []
        batch_size = 50

        try:
            for start in range(0, len(texts), batch_size):
                batch = texts[start : start + batch_size]
                response = client.models.embed_content(
                    model=self.settings.GEMINI_EMBEDDING_MODEL,
                    contents=batch,
                    config=types.EmbedContentConfig(task_type=task_type),
                )
                for emb in response.embeddings or []:
                    vectors.append([float(x) for x in emb.values])
        except Exception as exc:
            logger.exception("Gemini embedding request failed")
            raise EmbeddingProviderError(f"Gemini Embedding API error: {exc}") from exc

        if len(vectors) != len(texts):
            raise EmbeddingProviderError(
                f"Expected {len(texts)} embeddings from Gemini, received {len(vectors)}."
            )
        return vectors

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Generate dense embedding vectors for document chunks."""
        if not texts:
            return []
        if self.provider == "gemini":
            return self._embed_gemini(texts, task_type="RETRIEVAL_DOCUMENT")
        return self._embed_local(texts)

    def embed_query(self, text: str) -> List[float]:
        """Generate an embedding vector optimized for search queries."""
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Cannot embed an empty query.")
        if self.provider == "gemini":
            return self._embed_gemini([cleaned], task_type="RETRIEVAL_QUERY")[0]
        return self._embed_local([cleaned])[0]
