from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class MessageCreate(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    sources: list[dict] | None = None


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    sources: list[dict] | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ConversationDetailResponse(BaseModel):
    id: UUID
    title: str
    knowledge_base_id: UUID
    messages: list[MessageResponse]
    model_config = ConfigDict(from_attributes=True)
