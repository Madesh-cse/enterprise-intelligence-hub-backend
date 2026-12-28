from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    knowledge_base_id: UUID
    title: str = Field( default="New Research", min_length=1, max_length=200,)

class ConversationUpdate(BaseModel):
    title: str = Field( min_length=1, max_length=200, )

class ConversationResponse(BaseModel):
    id: UUID
    organization_id: UUID
    knowledge_base_id: UUID
    created_by: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ConversationListResponse(BaseModel):
    total: int
    conversations: list[ConversationResponse]
