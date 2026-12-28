from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.dependencies.auth import get_current_user
from app.dependencies.database import get_db
from app.models.user import User
from app.models.membership import Membership
from app.models.knowledge_base import KnowledgeBase
from app.schemas.rag import AskRequest, AskResponse
from app.services.rag.rag_generation_service import generate_rag_answer


router = APIRouter( prefix="/knowledge-bases", tags=["RAG"])


@router.post( "/{knowledge_base_id}/ask", response_model=AskResponse, status_code=status.HTTP_200_OK,)
def ask_knowledge_base( knowledge_base_id: UUID, data: AskRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user),):
    # Resolve authenticated user's organization membership
    membership = (
        db.query(Membership)
        .filter(Membership.user_id == current_user.id)
        .first()
    )

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not belong to an organization",
        )

    #  Verify knowledge base belongs to the user's organization
    knowledge_base = (
        db.query(KnowledgeBase)
        .filter(
            KnowledgeBase.id == knowledge_base_id,
            KnowledgeBase.organization_id == membership.organization_id,
        )
        .first()
    )

    if not knowledge_base:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )

    # Generate an answer using the RAG pipeline
    try:
        result = generate_rag_answer(
            query=data.question,
            organization_id=membership.organization_id,
            knowledge_base_id=knowledge_base.id,
            top_k=data.top_k,
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
