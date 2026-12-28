from uuid import UUID
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=2000,
        description="Question to ask the knowledge base"
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Number of relevant document chunks to retrieve"
    )


class RAGSourceResponse(BaseModel):
    source_label: str
    document_id: UUID
    chunk_id: UUID
    chunk_index: int
    content: str
    distance: float


class AskResponse(BaseModel):
    question: str
    answer: str
    sources: list[RAGSourceResponse]
    total_chunks: int
