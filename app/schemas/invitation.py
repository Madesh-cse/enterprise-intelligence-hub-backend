from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

class InvitationCreate(BaseModel):
    email: EmailStr
    role: str = Field(default="EMPLOYEE")


class InvitationResponse(BaseModel):
    id: str
    email: EmailStr
    role: str
    status: str
    expires_at: datetime


class InvitationAccept(BaseModel):
    token: str
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)


class InvitationListItem(BaseModel):
    id: str
    email: EmailStr
    role: str
    status: str
    expires_at: datetime
    created_at: datetime


class InvitationListResponse(BaseModel):
    total: int
    invitations: list[InvitationListItem]