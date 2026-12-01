"""Pydantic schemas for chat and conversation endpoints."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class Citation(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    section: str
    relevance_score: float
    excerpt: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[str] = Field(default=None, max_length=36)


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    answer: str
    citations: List[Citation]
    has_contradiction: bool = False
    is_not_found: bool = False
    provider_used: str
    latency_ms: int
    created_at: datetime


class MessageRead(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    citations: List[Citation] = []
    has_contradiction: bool = False
    is_not_found: bool = False
    provider_used: str = ""
    latency_ms: int = 0
    created_at: datetime


class ConversationSummary(BaseModel):
    id: str
    title: str
    message_count: int
    last_message_preview: str = ""
    created_at: datetime
    updated_at: datetime


class ConversationDetail(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[MessageRead]
