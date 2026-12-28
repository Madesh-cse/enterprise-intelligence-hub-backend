import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.dependencies.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.models.membership import Membership

from app.schemas.knowledge_base import (KnowledgeBaseCreate,KnowledgeBaseUpdate,KnowledgeBaseResponse,KnowledgeBaseListResponse)
from app.services.knowledge_base.knowledge_base_service import (
    create_knowledge_base,
    get_knowledge_bases,
    get_knowledge_base_by_id,
    update_knowledge_base,
    archive_knowledge_base,
    delete_knowledge_base
)


router = APIRouter(
    prefix="/knowledge-bases",
    tags=["Knowledge Bases"]
)


# Organization authorization helper
def get_authorized_membership(db: Session,current_user: User):
    membership = db.query(Membership).filter(
        Membership.user_id == current_user.id
    ).first()
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not belong to an organization"
        )
    return membership


# 1. Create Knowledge Base
@router.post("", response_model=KnowledgeBaseResponse,status_code=status.HTTP_201_CREATED)
def create_knowledge_base_endpoint(data: KnowledgeBaseCreate,db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    membership = get_authorized_membership(db, current_user)
    if membership.role not in ["ORGANIZATION_OWNER", "ADMIN"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to create knowledge bases"
        )

    knowledge_base = create_knowledge_base(
        db=db,
        organization_id=membership.organization_id,
        created_by=current_user.id,
        data=data
    )
    return knowledge_base


# 2. List Knowledge Bases
@router.get("",response_model=KnowledgeBaseListResponse)
def list_knowledge_bases_endpoint(db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    membership = get_authorized_membership(db, current_user)
    knowledge_bases = get_knowledge_bases(
        db=db,
        organization_id=membership.organization_id
    )

    return {
        "total": len(knowledge_bases),
        "knowledge_bases": knowledge_bases
    }


# 3. Get Knowledge Base Details
@router.get("/{knowledge_base_id}",response_model=KnowledgeBaseResponse)
def get_knowledge_base_endpoint(
    knowledge_base_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    membership = get_authorized_membership(db, current_user)
    return get_knowledge_base_by_id(
        db=db,
        organization_id=membership.organization_id,
        knowledge_base_id=knowledge_base_id
    )


# 4. Update Knowledge Base
@router.patch("/{knowledge_base_id}",response_model=KnowledgeBaseResponse)
def update_knowledge_base_endpoint(
    knowledge_base_id: uuid.UUID,
    data: KnowledgeBaseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    membership = get_authorized_membership(db, current_user)
    if membership.role not in ["ORGANIZATION_OWNER", "ADMIN"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update knowledge bases"
        )

    return update_knowledge_base(
        db=db,
        organization_id=membership.organization_id,
        knowledge_base_id=knowledge_base_id,
        data=data
    )


# 5. Archive Knowledge Base
@router.patch("/{knowledge_base_id}/archive",response_model=KnowledgeBaseResponse)
def archive_knowledge_base_endpoint(
    knowledge_base_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    membership = get_authorized_membership(db, current_user)
    if membership.role not in ["ORGANIZATION_OWNER", "ADMIN"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to archive knowledge bases"
        )
    return archive_knowledge_base(
        db=db,
        organization_id=membership.organization_id,
        knowledge_base_id=knowledge_base_id
    )


# 6. Delete Knowledge Base
@router.delete("/{knowledge_base_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_knowledge_base_endpoint(
    knowledge_base_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    membership = get_authorized_membership(db, current_user)
    if membership.role not in ["ORGANIZATION_OWNER", "ADMIN"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete knowledge bases"
        )

    delete_knowledge_base(
        db=db,
        organization_id=membership.organization_id,
        knowledge_base_id=knowledge_base_id
    )

    return None