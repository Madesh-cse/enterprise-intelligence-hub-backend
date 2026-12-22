from datetime import datetime
from uuid import UUID
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


DocumentStatus = Literal["UPLOADED","PROCESSING","READY","FAILED",]

class DocumentResponse(BaseModel):
    id: UUID
    organization_id: UUID
    knowledge_base_id: UUID
    uploaded_by: UUID | None
    original_filename: str
    file_type: str
    mime_type: str
    file_size: int = Field(ge=0)
    status: DocumentStatus
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class DocumentListResponse(BaseModel):
    total: int
    documents: list[DocumentResponse]
