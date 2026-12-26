"""Unified JWT-protected Gemini + RAG Copilot API for Employee, Manager, and HR."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_hr
from app.db.database import get_db
from app.models import User
from app.schemas.copilot import CopilotChatRequest
from app.services import copilot_service as svc
from app.services import gemini_service, rag_service

router = APIRouter(prefix="/copilot", tags=["AI Copilot (Gemini + RAG)"])


@router.get("/status")
def get_status(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.get_copilot_status(db)


@router.get("/models")
def get_models(_hr: User = Depends(require_hr)):
    """HR-only diagnostic to verify live Gemini models available to backend/.env."""
    return gemini_service.list_available_models()


@router.get("/context")
def get_context(
    scope: str | None = Query(default=None, pattern="^(employee|manager|hr)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.get_copilot_workspace_context(db, current_user, requested_scope=scope)


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.get_conversation_messages(db, current_user, conversation_id)


@router.post("/chat")
def post_chat(
    body: CopilotChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.ask_copilot(
        db,
        current_user,
        body.question,
        requested_scope=body.scope,
        conversation_id=body.conversation_id,
    )


@router.post("/reindex")
def reindex_knowledge_base(
    _hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    """HR-only action to rebuild the local FAISS RAG index without duplicating chunks."""
    return rag_service.build_or_refresh_index(db)
