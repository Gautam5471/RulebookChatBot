"""FastAPI shared dependencies for authentication and RAG services."""

from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.db_models import AdminUser
from app.services.rag_pipeline import RAGPipeline
from app.services.vector_store import VectorStoreService

bearer_scheme = HTTPBearer(auto_error=False)


def get_vector_store(request: Request) -> VectorStoreService:
    """Retrieve initialized VectorStoreService from application state."""
    return request.app.state.vector_store


def get_rag_pipeline(request: Request) -> RAGPipeline:
    """Retrieve initialized RAGPipeline from application state."""
    return request.app.state.rag_pipeline


def get_current_admin(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AdminUser:
    """Require valid Bearer JWT token corresponding to an existing administrator."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrator authentication required.",
        )

    payload = decode_access_token(credentials.credentials)
    if payload.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )

    admin = db.query(AdminUser).filter(AdminUser.username == payload["sub"]).first()
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrator account no longer exists.",
        )
    return admin


def get_optional_admin(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[AdminUser]:
    """Return authenticated AdminUser if valid Bearer token is present, else None."""
    if not credentials or credentials.scheme.lower() != "bearer":
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        if payload.get("role") != "admin":
            return None
        return db.query(AdminUser).filter(AdminUser.username == payload["sub"]).first()
    except HTTPException:
        return None
