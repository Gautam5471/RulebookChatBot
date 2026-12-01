"""Shared document ingestion and deletion service coordinating storage, ChromaDB, and SQLite."""

from __future__ import annotations

import logging
from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import ALLOWED_ACCESS_LEVELS, validate_uploaded_file
from app.models.db_models import Document, DocumentChunkMeta
from app.services.chunker import chunk_document
from app.services.document_processor import extract_document
from app.services.vector_store import VectorStoreService

logger = logging.getLogger(__name__)


def ingest_document(
    db: Session,
    vector_store: VectorStoreService,
    filename: str,
    content: bytes,
    access_level: str = "public",
    is_sample: bool = False,
    uploaded_by: str = "admin",
    settings: Settings | None = None,
) -> Document:
    """Validate, extract, chunk, embed, and persist an uploaded rulebook document."""
    cfg = settings or get_settings()
    norm_access = access_level.lower().strip()
    if norm_access not in ALLOWED_ACCESS_LEVELS:
        raise ValueError("access_level must be either 'public' or 'confidential'.")

    safe_name, file_type = validate_uploaded_file(
        filename=filename,
        content=content,
        max_bytes=cfg.max_upload_bytes,
    )

    doc_id = str(uuid4())
    stored_filename = f"{doc_id}_{safe_name}"
    target_path = cfg.upload_path / stored_filename

    extracted = extract_document(content=content, filename=safe_name, file_type=file_type)
    chunks = chunk_document(
        extracted=extracted,
        document_id=doc_id,
        access_level=norm_access,
        chunk_size=cfg.CHUNK_SIZE,
        chunk_overlap=cfg.CHUNK_OVERLAP,
    )
    if not chunks:
        raise ValueError(f"Document '{safe_name}' produced zero indexable text chunks.")

    target_path.write_bytes(content)
    try:
        vector_store.upsert_chunks(chunks)

        db_doc = Document(
            id=doc_id,
            filename=safe_name,
            stored_filename=stored_filename,
            file_type=file_type,
            file_size_bytes=len(content),
            page_count=extracted.page_count,
            chunk_count=len(chunks),
            access_level=norm_access,
            is_sample=is_sample,
            status="indexed",
            uploaded_by=uploaded_by,
        )
        db.add(db_doc)

        for ch in chunks:
            preview = ch.text[:400] + ("..." if len(ch.text) > 400 else "")
            db.add(
                DocumentChunkMeta(
                    id=ch.chunk_id,
                    document_id=doc_id,
                    chunk_index=ch.chunk_index,
                    page_number=ch.page_number,
                    section=ch.section,
                    char_count=ch.char_count,
                    preview_text=preview,
                )
            )
        db.commit()
        db.refresh(db_doc)
        return db_doc
    except Exception:
        db.rollback()
        vector_store.delete_document(doc_id)
        if target_path.exists():
            target_path.unlink(missing_ok=True)
        raise


def remove_document(
    db: Session,
    vector_store: VectorStoreService,
    doc: Document,
    settings: Settings | None = None,
) -> int:
    """Remove a document from ChromaDB, disk storage, and SQLite."""
    cfg = settings or get_settings()
    removed_vectors = vector_store.delete_document(doc.id)
    file_path = cfg.upload_path / doc.stored_filename
    if file_path.exists():
        file_path.unlink(missing_ok=True)
    db.delete(doc)
    db.commit()
    return removed_vectors


def seed_default_sample_rulebooks(
    db: Session,
    vector_store: VectorStoreService,
    settings: Settings | None = None,
    force: bool = False,
) -> int:
    """Seed fictional sample rulebook documents into an empty knowledge base."""
    cfg = settings or get_settings()
    if not force and db.query(Document).count() > 0:
        return 0

    sample_dir = Path(__file__).resolve().parents[3] / "sample_data"
    candidates = [
        sample_dir / "NovaPeak_Employee_Rulebook_2026_SAMPLE.pdf",
        sample_dir / "NovaPeak_Travel_Expense_Policy_SAMPLE.docx",
    ]
    existing_names = {row[0] for row in db.query(Document.filename).all()}
    seeded = 0

    for path in candidates:
        if not path.exists() or path.name in existing_names:
            continue
        try:
            ingest_document(
                db=db,
                vector_store=vector_store,
                filename=path.name,
                content=path.read_bytes(),
                access_level="public",
                is_sample=True,
                uploaded_by="system_seed",
                settings=cfg,
            )
            seeded += 1
        except Exception as exc:
            logger.warning("Failed to seed sample rulebook %s: %s", path.name, exc)
    return seeded
