from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.dependencies.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.models.membership import Membership
from app.schemas.invitation import (InvitationCreate,InvitationResponse,InvitationAccept)
from app.services.invitation_service import create_invitation,accept_invitation



router = APIRouter(
    prefix="/invitations",
    tags=["Invitations"]
)


@router.post("",status_code=status.HTTP_201_CREATED)
def invite_employee(data: InvitationCreate,db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    #Find the organization membership of current user
    membership = db.query(Membership).filter(
        Membership.user_id == current_user.id,
        Membership.role.in_(["ORGANIZATION_OWNER", "ADMIN"])
    ).first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to invite employees"
        )

    #Create invitation
    invitation, token = create_invitation(
        db=db,
        organization_id=membership.organization_id,
        invited_by=current_user.id,
        data=data
    )
    #Return invitation details
    return {
        "message": "Invitation created successfully",
        "invitation": {
            "id": str(invitation.id),
            "email": invitation.email,
            "role": invitation.role,
            "status": invitation.status,
            "expires_at": invitation.expires_at,
            "invitation_token": token
        }
    }


@router.post("/accept")
def accept_employee_invitation(data: InvitationAccept,db: Session = Depends(get_db)):
    user, membership = accept_invitation(db=db,data=data)
    return {
        "message": "Invitation accepted successfully",
        "user": {
            "id": str(user.id),
            "full_name": user.full_name,
            "email": user.email
        },
        "organization": {
            "id": str(membership.organization_id),
            "role": membership.role
        }
    }