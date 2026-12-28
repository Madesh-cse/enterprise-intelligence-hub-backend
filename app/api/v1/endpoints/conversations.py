from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.dependencies.auth import get_current_user
from app.dependencies.database import get_db
from app.models.user import User
from app.models.membership import Membership
from app.schemas.conversation import ( ConversationCreate, ConversationUpdate, ConversationResponse, ConversationListResponse,)
from app.schemas.message import ConversationDetailResponse
from app.services.conversations.conversation_service import ( create_conversation,get_conversations,get_conversation_by_id,update_conversation,delete_conversation,)
from app.schemas.rag import AskRequest, AskResponse
from app.services.conversations.conversation_rag_service import (ask_in_conversation,)

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)


def get_current_membership( db: Session, current_user: User,) -> Membership:
    membership = db.query(Membership).filter(
        Membership.user_id == current_user.id
    ).first()
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not belong to an organization",
        )
    return membership


@router.post( "",  response_model=ConversationResponse,  status_code=status.HTTP_201_CREATED,)
def create_new_conversation(  data: ConversationCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user),):
    membership = get_current_membership(db, current_user)
    try:
        return create_conversation(
            db=db,
            data=data,
            organization_id=membership.organization_id,
            user_id=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(  "",  response_model=ConversationListResponse,)
def list_conversations(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    membership = get_current_membership(db, current_user)
    total, conversations = get_conversations(
        db=db,
        organization_id=membership.organization_id,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
    )

    return {
        "total": total,
        "conversations": conversations,
    }


@router.get(  "/{conversation_id}",  response_model=ConversationDetailResponse,)
def retrieve_conversation(   conversation_id: UUID,   db: Session = Depends(get_db),   current_user: User = Depends(get_current_user),):
    membership = get_current_membership(db, current_user)
    conversation = get_conversation_by_id(
        db=db,
        conversation_id=conversation_id,
        organization_id=membership.organization_id,
        user_id=current_user.id,
    )

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    return conversation


@router.patch( "/{conversation_id}", response_model=ConversationResponse,)
def rename_conversation(
    conversation_id: UUID,
    data: ConversationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    membership = get_current_membership(db, current_user)
    conversation = get_conversation_by_id(
        db=db,
        conversation_id=conversation_id,
        organization_id=membership.organization_id,
        user_id=current_user.id,
    )

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    return update_conversation(db, conversation, data)


@router.delete(  "/{conversation_id}",  status_code=status.HTTP_204_NO_CONTENT,)
def remove_conversation( conversation_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user),):
    membership = get_current_membership(db, current_user)
    conversation = get_conversation_by_id(
        db=db,
        conversation_id=conversation_id,
        organization_id=membership.organization_id,
        user_id=current_user.id,
    )
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    delete_conversation(db, conversation)
    return None



@router.post( "/{conversation_id}/ask", response_model=AskResponse, status_code=status.HTTP_200_OK,)
def ask_conversation( conversation_id: UUID, data: AskRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user),):
    membership = get_current_membership(db, current_user)

    try:
        result = ask_in_conversation(
            db=db,
            conversation_id=conversation_id,
            organization_id=membership.organization_id,
            user_id=current_user.id,
            question=data.question,
            top_k=data.top_k,
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
