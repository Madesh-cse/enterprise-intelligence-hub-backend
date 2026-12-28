from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.dependencies.database import get_db
from app.schemas.auth import (RegisterRequest,LoginRequest,AuthResponse)
from app.services.auth.auth_service import (create_organization,login_user)
from app.core.jwt import create_access_token
from app.dependencies.auth import get_current_user
from app.schemas.auth import UserResponse
from app.models.user import User


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post("/register",response_model=AuthResponse,status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest,db: Session = Depends(get_db)):
    organization, user = create_organization(db=db,data=data)
    access_token = create_access_token(subject=str(user.id))
    return AuthResponse(
        access_token=access_token,
        token_type="bearer",
        user={
            "id": str(user.id),
            "full_name": user.full_name,
            "email": user.email,
            "is_active": user.is_active
        }
    )


@router.post("/login",response_model=AuthResponse)
def login(data: LoginRequest,db: Session = Depends(get_db)):
    return login_user(
        db=db,
        data=data
    )
    

@router.get("/me",response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return UserResponse(
        id=str(current_user.id),
        full_name=current_user.full_name,
        email=current_user.email,
        is_active=current_user.is_active
    )