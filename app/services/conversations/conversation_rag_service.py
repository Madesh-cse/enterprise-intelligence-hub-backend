from uuid import UUID
from sqlalchemy.orm import Session
from app.services.conversations.conversation_service import ( get_conversation_by_id,)
from app.services.conversations.message_service import create_message
from app.services.rag.rag_generation_service import generate_rag_answer


def ask_in_conversation(
    db: Session,
    conversation_id: UUID,
    organization_id: UUID,
    user_id: UUID,
    question: str,
    top_k: int = 5,
):
    conversation = get_conversation_by_id(
        db=db,
        conversation_id=conversation_id,
        organization_id=organization_id,
        user_id=user_id,
    )

    if not conversation:
        raise ValueError("Conversation not found")
    create_message(
        db=db,
        conversation_id=conversation_id,
        organization_id=organization_id,
        user_id=user_id,
        role="user",
        content=question,
    )
    result = generate_rag_answer(
        query=question,
        organization_id=organization_id,
        knowledge_base_id=conversation.knowledge_base_id,
        top_k=top_k,
    )

    serialized_sources = []
    for index, source in enumerate(result["sources"]):
        if hasattr(source, "model_dump"):
            source = source.model_dump(mode="json")

        serialized_sources.append(
            {
                "source_label": source.get(
                    "source_label", f"Source {index + 1}"
                ),
                "document_id": str(source["document_id"]),
                "chunk_id": str(source["chunk_id"]),
                "chunk_index": source["chunk_index"],
                "content": source["content"],
                "distance": source["distance"],
            }
        )

    create_message(
        db=db,
        conversation_id=conversation_id,
        organization_id=organization_id,
        user_id=user_id,
        role="assistant",
        content=result["answer"],
        sources=serialized_sources,
    )
    result["sources"] = serialized_sources

    return result
