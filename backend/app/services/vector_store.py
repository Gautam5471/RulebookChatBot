"""ChromaDB persistent vector database service with metadata filtering and hybrid reranking."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import chromadb

from app.core.config import Settings, get_settings
from app.services.chunker import DocumentChunk
from app.services.embeddings import EmbeddingService

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
    "from", "get", "how", "i", "if", "in", "is", "it", "many", "may", "me", "my",
    "of", "on", "or", "our", "should", "that", "the", "their", "them", "there",
    "they", "this", "to", "us", "was", "we", "what", "when", "where", "which",
    "who", "will", "with", "would", "you", "your", "company", "policy", "rulebook",
    "employee", "employees", "tell", "about", "please", "explain", "summarize",
}

TOKEN_RE = re.compile(r"[a-z0-9]{2,}")


@dataclass
class RetrievedChunk:
    """Chunk returned from vector similarity search with relevance metadata."""

    chunk_id: str
    document_id: str
    document_name: str
    file_type: str
    page_number: int
    section: str
    chunk_index: int
    access_level: str
    text: str
    semantic_score: float
    lexical_score: float
    relevance_score: float


def _tokenize_keywords(text: str) -> set[str]:
    return {tok for tok in TOKEN_RE.findall(text.lower()) if tok not in STOPWORDS}


class VectorStoreService:
    """Manages persistent ChromaDB storage and similarity search for rulebook chunks."""

    def __init__(
        self,
        settings: Settings | None = None,
        embedding_service: EmbeddingService | None = None,
        persist_dir: Path | str | None = None,
    ):
        self.settings = settings or get_settings()
        self.embedding_service = embedding_service or EmbeddingService(self.settings)
        target_dir = Path(persist_dir) if persist_dir else self.settings.chroma_path
        target_dir.mkdir(parents=True, exist_ok=True)
        self.persist_dir = str(target_dir)
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection_name = self.embedding_service.collection_name
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(self, chunks: List[DocumentChunk]) -> int:
        """Embed and upsert document chunks into ChromaDB."""
        if not chunks:
            return 0

        texts = [c.text for c in chunks]
        embeddings = self.embedding_service.embed_documents(texts)
        ids = [c.chunk_id for c in chunks]
        metadatas = [
            {
                "document_id": c.document_id,
                "document_name": c.document_name,
                "file_type": c.file_type,
                "page_number": int(c.page_number),
                "section": c.section,
                "chunk_index": int(c.chunk_index),
                "access_level": c.access_level,
            }
            for c in chunks
        ]

        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        return len(chunks)

    def delete_document(self, document_id: str) -> int:
        """Delete all vectors belonging to a document_id and return deleted count."""
        existing = self.collection.get(where={"document_id": document_id}, include=[])
        ids = existing.get("ids") or []
        if not ids:
            return 0
        self.collection.delete(ids=ids)
        return len(ids)

    def count(self) -> int:
        """Return total number of vectors currently indexed in the collection."""
        return int(self.collection.count())

    def query(
        self,
        query_text: str,
        top_k: Optional[int] = None,
        include_confidential: bool = False,
    ) -> List[RetrievedChunk]:
        """Retrieve top-k relevant chunks ranked by hybrid semantic + keyword relevance."""
        total = self.count()
        if total == 0:
            return []

        k = min(top_k or self.settings.RETRIEVAL_TOP_K, total)
        candidate_k = min(max(k * 2, 10), total)
        query_vector = self.embedding_service.embed_query(query_text)
        where_filter = None if include_confidential else {"access_level": "public"}

        try:
            raw = self.collection.query(
                query_embeddings=[query_vector],
                n_results=candidate_k,
                where=where_filter,
                include=["documents", "metadatas", "distances"],
            )
        except Exception:
            # Handle case where filter matches 0 rows in some Chroma versions
            return []

        ids = (raw.get("ids") or [[]])[0]
        docs = (raw.get("documents") or [[]])[0]
        metas = (raw.get("metadatas") or [[]])[0]
        dists = (raw.get("distances") or [[]])[0]

        query_tokens = _tokenize_keywords(query_text)
        results: List[RetrievedChunk] = []

        for cid, text, meta, dist in zip(ids, docs, metas, dists):
            semantic = max(0.0, min(1.0, 1.0 - float(dist)))
            doc_tokens = _tokenize_keywords(f"{meta.get('section', '')} {text}")
            if query_tokens:
                overlap = len(query_tokens & doc_tokens) / len(query_tokens)
            else:
                overlap = 0.0

            # Keep strong semantic grounding while rewarding exact policy keyword matches
            combined = round(0.78 * semantic + 0.22 * overlap, 4)
            results.append(
                RetrievedChunk(
                    chunk_id=cid,
                    document_id=str(meta.get("document_id", "")),
                    document_name=str(meta.get("document_name", "Unknown Document")),
                    file_type=str(meta.get("file_type", "pdf")),
                    page_number=int(meta.get("page_number", 1)),
                    section=str(meta.get("section", "General Policy")),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    access_level=str(meta.get("access_level", "public")),
                    text=text,
                    semantic_score=round(semantic, 4),
                    lexical_score=round(overlap, 4),
                    relevance_score=combined,
                )
            )

        results.sort(key=lambda item: item.relevance_score, reverse=True)
        return results[:k]
