from pydantic import BaseModel, EmailStr, Field, ConfigDict

class RegisterRequest(BaseModel):
    company_name: str = Field(min_length=2,max_length=150)
    full_name: str = Field(min_length=2,max_length=150)
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)
    industry: str | None = Field(default=None,max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)

class UserResponse(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    is_active: bool
    model_config = ConfigDict(from_attributes=True)

class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse