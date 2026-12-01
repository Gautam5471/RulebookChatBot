"""Chat and conversation history routes."""

import json
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_optional_admin, get_rag_pipeline
from app.core.database import get_db
from app.models.db_models import AdminUser, Conversation, Message, QueryLog
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    Citation,
    ConversationDetail,
    ConversationSummary,
    MessageRead,
)
from app.services.embeddings import EmbeddingProviderError
from app.services.llm import LLMProviderError
from app.services.rag_pipeline import RAGPipeline

router = APIRouter(prefix="/api", tags=["Chat"])


def _safe_parse_citations(raw_json: str) -> List[Citation]:
    try:
        items = json.loads(raw_json or "[]")
        return [Citation(**item) for item in items]
    except Exception:
        return []


@router.post("/chat", response_model=ChatResponse)
def ask_rulebook_question(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline),
    admin: Optional[AdminUser] = Depends(get_optional_admin),
):
    """Submit a natural language question and receive a grounded rulebook response with citations."""
    question = payload.question.strip()
    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty.",
        )

    conversation: Optional[Conversation] = None
    if payload.conversation_id:
        conversation = (
            db.query(Conversation).filter(Conversation.id == payload.conversation_id).first()
        )
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found.",
            )
    else:
        title_snippet = question[:60] + ("..." if len(question) > 60 else "")
        conversation = Conversation(title=title_snippet)
        db.add(conversation)
        db.flush()

    prior_rows = (
        db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in prior_rows[-8:]]

    try:
        result = rag_pipeline.answer_question(
            question=question,
            history=history,
            include_confidential=(admin is not None),
        )
    except (LLMProviderError, EmbeddingProviderError) as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI service is temporarily unavailable: {exc}",
        ) from exc

    user_msg = Message(
        conversation_id=conversation.id,
        role="user",
        content=question,
        citations_json="[]",
    )
    assistant_msg = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=result.answer,
        citations_json=json.dumps(result.citations),
        has_contradiction=result.has_contradiction,
        is_not_found=result.is_not_found,
        provider_used=result.provider_used,
        latency_ms=result.latency_ms,
    )
    query_log = QueryLog(
        conversation_id=conversation.id,
        question=question,
        topic_tag=result.topic_tag,
        chunks_retrieved=result.chunks_retrieved,
        top_score=result.top_score,
        is_not_found=result.is_not_found,
        has_contradiction=result.has_contradiction,
        latency_ms=result.latency_ms,
    )
    conversation.updated_at = datetime.now(timezone.utc)

    db.add(user_msg)
    db.add(assistant_msg)
    db.add(query_log)
    db.commit()
    db.refresh(assistant_msg)

    return ChatResponse(
        conversation_id=conversation.id,
        message_id=assistant_msg.id,
        answer=result.answer,
        citations=[Citation(**c) for c in result.citations],
        has_contradiction=result.has_contradiction,
        is_not_found=result.is_not_found,
        provider_used=result.provider_used,
        latency_ms=result.latency_ms,
        created_at=assistant_msg.created_at,
    )


@router.get("/conversations", response_model=List[ConversationSummary])
def list_conversations(
    limit: int = 30,
    db: Session = Depends(get_db),
):
    """List recent chat sessions for the sidebar history."""
    convs = (
        db.query(Conversation)
        .order_by(Conversation.updated_at.desc())
        .limit(min(limit, 100))
        .all()
    )
    summaries: List[ConversationSummary] = []
    for conv in convs:
        msgs = conv.messages
        if not msgs:
            continue
        last_preview = msgs[-1].content[:90].replace("\n", " ")
        if len(msgs[-1].content) > 90:
            last_preview += "..."
        summaries.append(
            ConversationSummary(
                id=conv.id,
                title=conv.title,
                message_count=len(msgs),
                last_message_preview=last_preview,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
            )
        )
    return summaries


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: str, db: Session = Depends(get_db)):
    """Load all messages and citations for a specific conversation."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")

    parsed_messages = [
        MessageRead(
            id=m.id,
            conversation_id=m.conversation_id,
            role=m.role,
            content=m.content,
            citations=_safe_parse_citations(m.citations_json),
            has_contradiction=m.has_contradiction,
            is_not_found=m.is_not_found,
            provider_used=m.provider_used,
            latency_ms=m.latency_ms,
            created_at=m.created_at,
        )
        for m in conv.messages
    ]
    return ConversationDetail(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=parsed_messages,
    )


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_200_OK)
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
    """Clear/delete a chat conversation and its messages."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    db.delete(conv)
    db.commit()
    return {"message": "Conversation cleared.", "deleted_conversation_id": conversation_id}
