from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.membership import Membership
from app.models.user import User
from app.schemas.organization import UpdateMemberRole


def update_member_role(db: Session,current_user_id,target_user_id,data: UpdateMemberRole):
    #Find the authenticated user's organization membership
    actor_membership = db.query(Membership).filter(
        Membership.user_id == current_user_id
    ).first()

    if not actor_membership:
        raise HTTPException(status_code=403,detail="Organization membership not found")
    #Check permission
    if actor_membership.role not in ["ORGANIZATION_OWNER", "ADMIN"]:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to update roles"
        )

    #Prevent users from changing their own role
    if str(current_user_id) == str(target_user_id):
        raise HTTPException(status_code=403,detail="You cannot change your own role")
    allowed_roles = {"ADMIN", "MANAGER", "EMPLOYEE", "VIEWER"}

    if data.role not in allowed_roles:
        raise HTTPException(status_code=400,detail="Invalid role" )

    # Only the owner can promote someone to ADMIN
    if data.role == "ADMIN" and actor_membership.role != "ORGANIZATION_OWNER":
        raise HTTPException(status_code=403,detail="Only the organization owner can assign ADMIN")

    #Find the target within the same organization
    target_membership = db.query(Membership).filter(
        Membership.user_id == target_user_id,
        # this condition help us update a role based on only within an organization
        Membership.organization_id == actor_membership.organization_id
    ).first()

    if not target_membership:
        raise HTTPException(status_code=404,detail="Member not found in this organization")
    #Protect the organization owner
    if target_membership.role == "ORGANIZATION_OWNER":
        raise HTTPException(status_code=403,detail="Organization owner role cannot be changed here")
    # Update role
    target_membership.role = data.role
    db.commit()
    db.refresh(target_membership)
    return target_membership


def suspend_member(db: Session,current_user_id,target_user_id):
    #Find the current user's organization membership
    actor_membership = db.query(Membership).filter(
        Membership.user_id == current_user_id
    ).first()

    if not actor_membership:
        raise HTTPException(status_code=403,detail="Organization membership not found")
    #Check authorization
    if actor_membership.role not in ["ORGANIZATION_OWNER", "ADMIN"]:
        raise HTTPException(status_code=403,detail="You do not have permission to suspend members")
    if str(current_user_id) == str(target_user_id):
        raise HTTPException(status_code=403, detail="You cannot suspend yourself")

    #Find target membership within the same organization
    target_membership = db.query(Membership).filter(
        Membership.user_id == target_user_id,
        Membership.organization_id == actor_membership.organization_id
    ).first()

    if not target_membership:
        raise HTTPException( status_code=404,detail="Member not found in this organization")

    #Protect organization owner
    if target_membership.role == "ORGANIZATION_OWNER":
        raise HTTPException(status_code=403,detail="Organization owner cannot be suspended")

    target_user = db.query(User).filter(
        User.id == target_user_id
    ).first()

    if not target_user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )
    #Suspend employee
    target_user.is_active = False
    db.commit()
    db.refresh(target_user)
    return target_user



def activate_member(db: Session,current_user_id,target_user_id):
    #Find current user's organization membership
    actor_membership = db.query(Membership).filter(
        Membership.user_id == current_user_id
    ).first()

    if not actor_membership:
        raise HTTPException(status_code=403,detail="Organization membership not found")
    if actor_membership.role not in ["ORGANIZATION_OWNER", "ADMIN"]:
        raise HTTPException(status_code=403,detail="You do not have permission to activate members")

    if str(current_user_id) == str(target_user_id):
        raise HTTPException(status_code=400,detail="You cannot reactivate yourself")

    #Find target membership in the same organization
    target_membership = db.query(Membership).filter(
        Membership.user_id == target_user_id,
        Membership.organization_id == actor_membership.organization_id
    ).first()

    if not target_membership:
        raise HTTPException(status_code=404, detail="Member not found in this organization")

    target_user = db.query(User).filter(
        User.id == target_user_id
    ).first()

    if not target_user:
        raise HTTPException(status_code=404,detail="User not found" )
    #Reactivate employee
    target_user.is_active = True
    db.commit()
    db.refresh(target_user)

    return target_user




def remove_member(db: Session,current_user_id,target_user_id):
    #Find the current user's organization membership
    actor_membership = db.query(Membership).filter(
        Membership.user_id == current_user_id
    ).first()

    if not actor_membership:
        raise HTTPException(status_code=403,detail="Organization membership not found")
    if actor_membership.role not in ["ORGANIZATION_OWNER", "ADMIN"]:
        raise HTTPException(status_code=403,detail="You do not have permission to remove members")
    if current_user_id == target_user_id:
        raise HTTPException( status_code=403, detail="You cannot remove yourself")
    target_membership = db.query(Membership).filter(
        Membership.user_id == target_user_id,
        Membership.organization_id == actor_membership.organization_id
    ).first()

    if not target_membership:
        raise HTTPException(status_code=404,detail="Member not found in this organization")
    #Protect organization owner
    if target_membership.role == "ORGANIZATION_OWNER":
        raise HTTPException(status_code=403,detail="Organization owner cannot be removed")

    #Prevent admins from removing other admins
    if (actor_membership.role == "ADMIN"and target_membership.role == "ADMIN"):
        raise HTTPException(status_code=403, detail="Admins cannot remove other admins")

    # Delete membership, not user account
    db.delete(target_membership)
    db.commit()
    return {
        "user_id": str(target_user_id),
        "organization_id": str(actor_membership.organization_id)
    }