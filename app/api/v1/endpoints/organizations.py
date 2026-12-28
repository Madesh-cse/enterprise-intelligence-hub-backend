import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.dependencies.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.models.membership import Membership
from fastapi import HTTPException, status
from app.schemas.organization import UpdateMemberRole
from app.services.organization.organization_service import update_member_role,suspend_member,activate_member,remove_member

router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"]
)


@router.get("/members")
def get_organization_members(db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    membership = db.query(Membership).filter(
        Membership.user_id == current_user.id
    ).first()

    if not membership:
        return {"total": 0, "members": []}

    members = (
        db.query(User, Membership)
        .join(Membership, Membership.user_id == User.id)
        .filter(
            Membership.organization_id == membership.organization_id
        )
        .all()
    )

    return {
        "total": len(members),
        "members": [
            {
                "user_id": str(user.id),
                "full_name": user.full_name,
                "email": user.email,
                "role": member.role,
                "is_active": user.is_active
            }
            for user, member in members
        ]
    }
    
    
@router.patch("/members/{user_id}/role")
def change_member_role(user_id: str,data: UpdateMemberRole,db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    try:
        target_user_id = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid user ID"
        )
    updated_membership = update_member_role(
        db=db,
        current_user_id=current_user.id,
        target_user_id=target_user_id,
        data=data
    )
    return {
        "message": "Member role updated successfully",
        "user_id": str(updated_membership.user_id),
        "role": updated_membership.role
    }
    


@router.patch("/members/{user_id}/suspend")
def suspend_organization_member(user_id: str, db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    try:
        target_user_id = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid user ID"
        )
    user = suspend_member(db=db,current_user_id=current_user.id,target_user_id=target_user_id)
    return {
        "message": "Member suspended successfully",
        "user_id": str(user.id),
        "is_active": user.is_active
    }
    
    

@router.patch("/members/{user_id}/activate")
def activate_organization_member(user_id: str,db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        target_user_id = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400,detail="Invalid user ID")
    user = activate_member(db=db,current_user_id=current_user.id,target_user_id=target_user_id)
    return {
        "message": "Member activated successfully",
        "user_id": str(user.id),
        "is_active": user.is_active
    }
    
    
@router.delete("/members/{user_id}")
def remove_organization_member(user_id: str,db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    try:
        target_user_id = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400,detail="Invalid user ID")
    result = remove_member(
        db=db,
        current_user_id=current_user.id,
        target_user_id=target_user_id
    )

    return {
        "message": "Member removed successfully",
        **result
    }