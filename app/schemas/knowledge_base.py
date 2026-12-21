from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


# Create Knowledge Base
class KnowledgeBaseCreate(BaseModel):
    name: str = Field(
        min_length=3,
        max_length=150
    )

    description: str | None = Field(
        default=None,
        max_length=2000
    )


# Update Knowledge Base
class KnowledgeBaseUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=3,
        max_length=150
    )

    description: str | None = Field(
        default=None,
        max_length=2000
    )


# Knowledge Base Response
class KnowledgeBaseResponse(BaseModel):
    id: UUID
    organization_id: UUID
    name: str
    description: str | None
    status: str
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Knowledge Base List Response
class KnowledgeBaseListResponse(BaseModel):
    total: int
    knowledge_bases: list[KnowledgeBaseResponse]