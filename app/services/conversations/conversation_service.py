from uuid import UUID
from sqlalchemy.orm import Session
from app.models.conversation import Conversation
from app.models.knowledge_base import KnowledgeBase
from app.schemas.conversation import ConversationCreate, ConversationUpdate


def create_conversation(db: Session,data: ConversationCreate,organization_id: UUID,user_id: UUID,) -> Conversation:
    # Verify that the Knowledge Base belongs to this organization
    knowledge_base = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == data.knowledge_base_id,
        KnowledgeBase.organization_id == organization_id,
    ).first()

    if not knowledge_base:
        raise ValueError("Knowledge Base not found")

    conversation = Conversation(
        organization_id=organization_id,
        knowledge_base_id=data.knowledge_base_id,
        created_by=user_id,
        title=data.title,
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def get_conversations(  db: Session,  organization_id: UUID,  user_id: UUID,  skip: int = 0,  limit: int = 20,):
    query = db.query(Conversation).filter(
        Conversation.organization_id == organization_id,
        Conversation.created_by == user_id,
    )

    total = query.count()
    conversations = (
        query.order_by(Conversation.updated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return total, conversations


def get_conversation_by_id( db: Session, conversation_id: UUID, organization_id: UUID,   user_id: UUID,):
    return db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.organization_id == organization_id,
        Conversation.created_by == user_id,
    ).first()


def update_conversation( db: Session, conversation: Conversation, data: ConversationUpdate,) -> Conversation:

    conversation.title = data.title
    db.commit()
    db.refresh(conversation)
    return conversation


def delete_conversation(  db: Session,  conversation: Conversation,) -> None:
    db.delete(conversation)
    db.commit()
