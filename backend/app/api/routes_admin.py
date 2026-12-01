"""Administrator analytics, recent conversations, and knowledge base status routes."""

from collections import Counter
from typing import Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_rag_pipeline, get_vector_store
from app.core.config import get_settings
from app.core.database import get_db
from app.models.db_models import AdminUser, Conversation, Document, QueryLog
from app.schemas.admin import (
    AdminDashboardStats,
    DailyQueryStat,
    KnowledgeBaseStatus,
    RecentConversationItem,
    TopicStat,
)
from app.services.rag_pipeline import RAGPipeline
from app.services.vector_store import VectorStoreService

router = APIRouter(prefix="/api/admin", tags=["Admin Dashboard"])


@router.get("/stats", response_model=AdminDashboardStats)
def get_admin_dashboard_stats(
    db: Session = Depends(get_db),
    _admin: AdminUser = Depends(get_current_admin),
    vector_store: VectorStoreService = Depends(get_vector_store),
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline),
):
    """Return comprehensive document, query, and knowledge base telemetry (admin only)."""
    settings = get_settings()
    docs = db.query(Document).all()
    logs = db.query(QueryLog).order_by(QueryLog.created_at.desc()).all()
    convs = db.query(Conversation).order_by(Conversation.updated_at.desc()).limit(12).all()

    public_docs = sum(1 for d in docs if d.access_level == "public")
    confidential_docs = sum(1 for d in docs if d.access_level == "confidential")
    docs_by_type: Dict[str, int] = dict(Counter(d.file_type.upper() for d in docs))

    total_questions = len(logs)
    not_found_count = sum(1 for lg in logs if lg.is_not_found)
    answered_count = total_questions - not_found_count
    contradiction_count = sum(1 for lg in logs if lg.has_contradiction)
    avg_latency = (
        round(sum(lg.latency_ms for lg in logs) / total_questions, 1)
        if total_questions > 0
        else 0.0
    )

    topic_counts = Counter(lg.topic_tag for lg in logs)
    top_topics = [
        TopicStat(topic=topic, count=cnt) for topic, cnt in topic_counts.most_common(6)
    ]

    daily_counts: Counter[str] = Counter()
    for lg in logs:
        if lg.created_at:
            daily_counts[lg.created_at.strftime("%Y-%m-%d")] += 1
    daily_queries = [
        DailyQueryStat(date=day, count=cnt)
        for day, cnt in sorted(daily_counts.items())[-7:]
    ]

    recent_convs: List[RecentConversationItem] = []
    for c in convs:
        msgs = c.messages
        if not msgs:
            continue
        user_msgs = [m for m in msgs if m.role == "user"]
        assistant_msgs = [m for m in msgs if m.role == "assistant"]
        last_q = user_msgs[-1].content if user_msgs else c.title
        last_not_found = assistant_msgs[-1].is_not_found if assistant_msgs else False
        recent_convs.append(
            RecentConversationItem(
                id=c.id,
                title=c.title,
                message_count=len(msgs),
                last_question=last_q[:120],
                is_not_found=last_not_found,
                updated_at=c.updated_at,
            )
        )

    llm_provider = settings.effective_llm_provider
    llm_model = (
        settings.GEMINI_CHAT_MODEL
        if llm_provider == "gemini"
        else settings.OPENAI_MODEL
        if llm_provider == "openai_compatible"
        else "Local Grounded Synthesizer"
    )

    kb_status = KnowledgeBaseStatus(
        vector_store_backend="ChromaDB (Persistent)",
        chroma_persist_dir=vector_store.persist_dir,
        collection_name=vector_store.collection_name,
        total_indexed_chunks=vector_store.count(),
        total_documents=len(docs),
        public_documents=public_docs,
        confidential_documents=confidential_docs,
        llm_provider=rag_pipeline.llm_service.provider_label,
        llm_model=llm_model,
        llm_api_configured=(settings.is_gemini_configured or settings.is_openai_configured),
        embedding_provider=vector_store.embedding_service.provider,
        embedding_model=vector_store.embedding_service.model_name,
        status="healthy" if vector_store.count() > 0 else "empty",
    )

    return AdminDashboardStats(
        total_documents=len(docs),
        public_documents=public_docs,
        confidential_documents=confidential_docs,
        total_chunks=vector_store.count(),
        total_questions_asked=total_questions,
        answered_questions=answered_count,
        not_found_questions=not_found_count,
        contradiction_alerts=contradiction_count,
        total_conversations=db.query(Conversation).count(),
        average_latency_ms=avg_latency,
        documents_by_type=docs_by_type,
        top_topics=top_topics,
        daily_queries=daily_queries,
        recent_conversations=recent_convs,
        knowledge_base=kb_status,
    )
