from pydantic import BaseModel, Field

class UpdateMemberRole(BaseModel):
    role: str = Field(..., description="New organization role")