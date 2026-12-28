from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.dependencies.auth import get_current_user
from app.dependencies.database import get_db
from app.models.user import User
from app.models.membership import Membership
from app.schemas.message import ( MessageCreate, MessageResponse,)
from app.services.conversations.message_service import (create_message,get_conversation_messages,)


router = APIRouter(
    prefix="/messages",
    tags=["Messages"],
)


def get_current_membership(  db: Session,  current_user: User,) -> Membership:
    membership = db.query(Membership).filter(
        Membership.user_id == current_user.id
    ).first()
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not belong to an organization",
        )

    return membership


@router.post( "/{conversation_id}", response_model=MessageResponse, status_code=status.HTTP_201_CREATED,)
def save_message( conversation_id: UUID,  data: MessageCreate,  db: Session = Depends(get_db),  current_user: User = Depends(get_current_user),):
    membership = get_current_membership(db, current_user)
    try:
        return create_message(
            db=db,
            conversation_id=conversation_id,
            organization_id=membership.organization_id,
            user_id=current_user.id,
            role=data.role,
            content=data.content,
            sources=data.sources,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get("/{conversation_id}",response_model=list[MessageResponse],)
def list_messages(  conversation_id: UUID,  db: Session = Depends(get_db),  current_user: User = Depends(get_current_user),):
    membership = get_current_membership(db, current_user)
    try:
        return get_conversation_messages(
            db=db,
            conversation_id=conversation_id,
            organization_id=membership.organization_id,
            user_id=current_user.id,
        )

    except ValueError as exc:
        raise HTTPException( status_code=status.HTTP_404_NOT_FOUND,  detail=str(exc), ) from exc
