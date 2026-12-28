from uuid import UUID
from sqlalchemy.orm import Session
from app.models.conversation import Conversation
from app.models.message import Message


def create_message( db: Session, conversation_id: UUID, organization_id: UUID, user_id: UUID, role: str,  content: str,  sources: list[dict] | None = None,) -> Message:
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.organization_id == organization_id,
        Conversation.created_by == user_id,
    ).first()

    if not conversation:
        raise ValueError("Conversation not found")
    message = Message( conversation_id=conversation_id, role=role, content=content, sources=sources, )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def get_conversation_messages( db: Session, conversation_id: UUID,  organization_id: UUID,  user_id: UUID,):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.organization_id == organization_id,
        Conversation.created_by == user_id,
    ).first()

    if not conversation:
        raise ValueError("Conversation not found")
    return (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )
