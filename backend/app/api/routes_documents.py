"""Document listing, upload, inspection, and deletion routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_optional_admin, get_vector_store
from app.core.database import get_db
from app.models.db_models import AdminUser, Document, DocumentChunkMeta
from app.schemas.document import (
    DocumentChunkPreview,
    DocumentDeleteResponse,
    DocumentDetailResponse,
    DocumentRead,
    UploadResponse,
)
from app.services.embeddings import EmbeddingProviderError
from app.services.ingestion_service import (
    ingest_document,
    remove_document,
    seed_default_sample_rulebooks,
)
from app.services.vector_store import VectorStoreService

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.get("", response_model=List[DocumentRead])
def list_documents(
    include_confidential: bool = Query(default=False),
    db: Session = Depends(get_db),
    admin: Optional[AdminUser] = Depends(get_optional_admin),
):
    """List rulebook documents. Confidential documents are visible only to authenticated admins."""
    query = db.query(Document)
    if not (include_confidential and admin is not None):
        query = query.filter(Document.access_level == "public")
    return query.order_by(Document.created_at.desc()).all()


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    access_level: str = Form(default="public"),
    db: Session = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
    vector_store: VectorStoreService = Depends(get_vector_store),
):
    """Upload, validate, chunk, embed, and index a PDF, DOCX, or TXT rulebook (admin only)."""
    content = await file.read()
    try:
        doc = ingest_document(
            db=db,
            vector_store=vector_store,
            filename=file.filename or "rulebook.txt",
            content=content,
            access_level=access_level,
            is_sample=False,
            uploaded_by=admin.username,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except EmbeddingProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return UploadResponse(
        message=f"Successfully indexed '{doc.filename}' into {doc.chunk_count} knowledge chunks.",
        document=DocumentRead.model_validate(doc),
    )


@router.post("/seed-sample", status_code=status.HTTP_200_OK)
def restore_sample_rulebooks(
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(get_current_admin),
    vector_store: VectorStoreService = Depends(get_vector_store),
):
    """Load fictional sample rulebook documents into the knowledge base (admin only)."""
    count = seed_default_sample_rulebooks(db=db, vector_store=vector_store, force=True)
    return {
        "message": f"Loaded {count} sample rulebook document(s)." if count else "Sample rulebook documents are already loaded.",
        "seeded_count": count,
    }


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document_detail(
    document_id: str,
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(get_current_admin),
):
    """Inspect metadata and chunk breakdown for a specific document (admin only)."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    chunks = (
        db.query(DocumentChunkMeta)
        .filter(DocumentChunkMeta.document_id == document_id)
        .order_by(DocumentChunkMeta.chunk_index.asc())
        .all()
    )
    return DocumentDetailResponse(
        document=DocumentRead.model_validate(doc),
        chunks=[DocumentChunkPreview.model_validate(ch) for ch in chunks],
    )


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(get_current_admin),
    vector_store: VectorStoreService = Depends(get_vector_store),
):
    """Delete a rulebook document and purge its vectors from ChromaDB (admin only)."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    removed_chunks = remove_document(db=db, vector_store=vector_store, doc=doc)
    return DocumentDeleteResponse(
        message=f"Deleted '{doc.filename}' and purged {removed_chunks} vector chunk(s).",
        deleted_document_id=document_id,
        removed_chunks=removed_chunks,
    )
