"""Pydantic schemas for admin dashboard analytics and knowledge base status."""

from datetime import datetime
from typing import Dict, List

from pydantic import BaseModel


class TopicStat(BaseModel):
    topic: str
    count: int


class DailyQueryStat(BaseModel):
    date: str
    count: int


class KnowledgeBaseStatus(BaseModel):
    vector_store_backend: str = "ChromaDB"
    chroma_persist_dir: str
    collection_name: str
    total_indexed_chunks: int
    total_documents: int
    public_documents: int
    confidential_documents: int
    llm_provider: str
    llm_model: str
    llm_api_configured: bool
    embedding_provider: str
    embedding_model: str
    status: str = "healthy"


class RecentConversationItem(BaseModel):
    id: str
    title: str
    message_count: int
    last_question: str
    is_not_found: bool
    updated_at: datetime


class AdminDashboardStats(BaseModel):
    total_documents: int
    public_documents: int
    confidential_documents: int
    total_chunks: int
    total_questions_asked: int
    answered_questions: int
    not_found_questions: int
    contradiction_alerts: int
    total_conversations: int
    average_latency_ms: float
    documents_by_type: Dict[str, int]
    top_topics: List[TopicStat]
    daily_queries: List[DailyQueryStat]
    recent_conversations: List[RecentConversationItem]
    knowledge_base: KnowledgeBaseStatus
