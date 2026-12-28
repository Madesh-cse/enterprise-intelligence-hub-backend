import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.invitation import Invitation
from app.models.user import User
from app.models.membership import Membership
from app.schemas.invitation import InvitationCreate
from app.models.organization import Organization
from app.core.security import hash_password
from app.schemas.invitation import InvitationAccept


def hash_invitation_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_invitation(db: Session,organization_id,invited_by,data: InvitationCreate):
    email = data.email.lower().strip()
    #Check whether employee already exists
    user = db.query(User).filter(User.email == email).first()
    if user:
        membership = db.query(Membership).filter(
            Membership.user_id == user.id,
            Membership.organization_id == organization_id
        ).first()

        if membership:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User already belongs to this organization"
            )

    # 2. Check pending invitation
    existing_invitation = db.query(Invitation).filter(
        Invitation.organization_id == organization_id,
        Invitation.email == email,
        Invitation.status == "PENDING"
    ).first()

    if existing_invitation:
        if existing_invitation.expires_at > datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An active invitation already exists"
            )

        existing_invitation.status = "EXPIRED"

    #Validate role
    allowed_roles = {"ADMIN", "MANAGER","EMPLOYEE","VIEWER" }
    if data.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid invitation role"
        )
    #Generate secure invitation token
    token = secrets.token_urlsafe(32)
    token_hash = hash_invitation_token(token)
    #Set expiration (48 hours)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=48)

    # 6. Create invitation
    invitation = Invitation(
        organization_id=organization_id,
        email=email,
        role=data.role,
        token_hash=token_hash,
        status="PENDING",
        expires_at=expires_at,
        invited_by=invited_by
    )

    try:
        db.add(invitation)
        db.commit()
        db.refresh(invitation)

    except Exception:
        db.rollback()
        raise
    # Return raw token only once.
    return invitation, token



# Accept invitation service
def accept_invitation(db: Session,data: InvitationAccept):
    # Hash received token
    token_hash = hash_invitation_token(data.token)
    invitation = db.query(Invitation).filter(
        Invitation.token_hash == token_hash
    ).with_for_update().first()
    if not invitation:
        raise HTTPException(
            status_code=404,
            detail="Invalid invitation token"
        )
    if invitation.status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail="Invitation is no longer active"
        )
    if invitation.expires_at <= datetime.now(timezone.utc):
        invitation.status = "EXPIRED"
        db.commit()

        raise HTTPException(status_code=400,detail="Invitation has expired")
    organization = db.query(Organization).filter(
        Organization.id == invitation.organization_id
    ).first()
    if not organization:
        raise HTTPException(
            status_code=404,
            detail="Organization not found"
        )

    try:
        user = db.query(User).filter(
            User.email == invitation.email
        ).first()

        if user:
            if not user.is_active:
                raise HTTPException(
                    status_code=403,
                    detail="User account is inactive"
                )
        else:
            user = User(
                full_name=data.full_name,
                email=invitation.email,
                password_hash=hash_password(data.password),
                is_active=True
            )

            db.add(user)
            db.flush()
        existing_membership = db.query(Membership).filter(
            Membership.user_id == user.id,
            Membership.organization_id == invitation.organization_id
        ).first()
        if existing_membership:
            raise HTTPException(
                status_code=409,
                detail="User already belongs to this organization"
            )

        membership = Membership(
            user_id=user.id,
            organization_id=invitation.organization_id,
            role=invitation.role
        )

        db.add(membership)
        # Update invitation status
        invitation.status = "ACCEPTED"
        db.commit()
        db.refresh(user)
        db.refresh(membership)
        return user, membership

    except Exception:
        db.rollback()
        raise
    
    
# Reset the invitation link with the the invitation id and organization id
def resend_invitation(db: Session,organization_id,invitation_id):
    invitation = db.query(Invitation).filter(
        Invitation.id == invitation_id,
        Invitation.organization_id == organization_id
    ).first()

    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found"
        )

    if invitation.status != "PENDING":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending invitations can be resent"
        )

    # Generate a new secure token
    token = secrets.token_urlsafe(32)

    # Update token hash
    invitation.token_hash = hash_invitation_token(token)

    # Reset expiration to 48 hours
    invitation.expires_at = (
        datetime.now(timezone.utc) + timedelta(hours=48)
    )

    try:
        db.commit()
        db.refresh(invitation)

    except Exception:
        db.rollback()
        raise

    return invitation, token


# Revoke a invitation service
def revoke_invitation(db: Session,organization_id, invitation_id):
    invitation = db.query(Invitation).filter(
        Invitation.id == invitation_id,
        Invitation.organization_id == organization_id
    ).first()
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found"
        )
    if invitation.status != "PENDING":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending invitations can be revoked"
        )

    try:
        invitation.status = "REVOKED"
        db.commit()
        db.refresh(invitation)

    except Exception:
        db.rollback()
        raise
    return invitation