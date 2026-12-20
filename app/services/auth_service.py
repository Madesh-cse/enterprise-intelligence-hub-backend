import re
import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.organization import Organization
from app.models.user import User
from app.models.membership import Membership
from app.schemas.auth import RegisterRequest
from app.core.security import hash_password
from app.schemas.auth import LoginRequest, AuthResponse, UserResponse
from app.core.security import verify_password
from app.core.jwt import create_access_token


def create_organization(db: Session,data: RegisterRequest):
    # 1. Check whether the user already exists
    existing_user = db.query(User).filter(User.email == data.email).first()
    if existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Email is already registered")
    try:
        # 2. Generate organization slug
        base_slug = re.sub( r"[^a-z0-9]+","-",data.company_name.lower()).strip("-")
        if not base_slug:
            base_slug = "organization"
        slug = base_slug
        # Ensure slug uniqueness
        existing_org = db.query(Organization).filter(Organization.slug == slug).first()
        if existing_org:
            slug = f"{base_slug}-{uuid.uuid4().hex[:8]}"
        # 3. Create organization
        organization = Organization(
            name=data.company_name,
            slug=slug,
            company_email=data.email,
            industry=data.industry
        )

        db.add(organization)
        db.flush()
        # 4. Create company owner
        user = User(
            full_name=data.full_name,
            email=data.email,
            password_hash=hash_password(data.password),
            is_active=True
        )

        db.add(user)
        db.flush()

        # 5. Create organization membership
        membership = Membership(
            user_id=user.id,
            organization_id=organization.id,
            role="ORGANIZATION_OWNER"
        )

        db.add(membership)
        # 6. Commit all records together
        db.commit()
        db.refresh(organization)
        db.refresh(user)
        return organization, user

    except Exception:
        db.rollback()
        raise
    

# Login service
def login_user(db: Session,data: LoginRequest) -> AuthResponse:
    user = db.query(User).filter(User.email == data.email).first()
    #Verify user exists and password is correct
    if not user or not verify_password(data.password,user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    #Check whether account is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive"
        )
    #Generate JWT access token
    access_token = create_access_token(subject=str(user.id))
    #Return authenticated user response
    return AuthResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse(
            id=str(user.id),
            full_name=user.full_name,
            email=user.email,
            is_active=user.is_active
        )
    )