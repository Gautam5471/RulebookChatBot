"""Pydantic schemas for document management endpoints."""

from datetime import datetime
from typing import List, Literal

from pydantic import BaseModel


class DocumentRead(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size_bytes: int
    page_count: int
    chunk_count: int
    access_level: Literal["public", "confidential"]
    is_sample: bool
    status: str
    uploaded_by: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentChunkPreview(BaseModel):
    id: str
    chunk_index: int
    page_number: int
    section: str
    char_count: int
    preview_text: str

    model_config = {"from_attributes": True}


class UploadResponse(BaseModel):
    message: str
    document: DocumentRead


class DocumentDeleteResponse(BaseModel):
    message: str
    deleted_document_id: str
    removed_chunks: int


class DocumentDetailResponse(BaseModel):
    document: DocumentRead
    chunks: List[DocumentChunkPreview]
