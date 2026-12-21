import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.knowledge_base import KnowledgeBase
from app.schemas.knowledge_base import (KnowledgeBaseCreate,KnowledgeBaseUpdate)


# 1. Create Knowledge Base
def create_knowledge_base(db: Session,organization_id: uuid.UUID,created_by: uuid.UUID,data: KnowledgeBaseCreate):
    name = data.name.strip()
    if not name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Knowledge base name cannot be empty"
        )

    existing = db.query(KnowledgeBase).filter(
        KnowledgeBase.organization_id == organization_id,
        KnowledgeBase.name == name
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Knowledge base with this name already exists"
        )
    knowledge_base = KnowledgeBase(
        organization_id=organization_id,
        created_by=created_by,
        name=name,
        description=data.description
    )
    try:
        db.add(knowledge_base)
        db.commit()
        db.refresh(knowledge_base)
        return knowledge_base

    except Exception:
        db.rollback()
        raise


# 2. List Knowledge Bases
def get_knowledge_bases(db: Session,organization_id: uuid.UUID):
    return db.query(KnowledgeBase).filter(
        KnowledgeBase.organization_id == organization_id
    ).order_by(
        KnowledgeBase.created_at.desc()
    ).all()


# 3. Get Knowledge Base by ID
def get_knowledge_base_by_id(db: Session,organization_id: uuid.UUID,knowledge_base_id: uuid.UUID):
    knowledge_base = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == knowledge_base_id,
        KnowledgeBase.organization_id == organization_id
    ).first()
    if not knowledge_base:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found"
        )
    return knowledge_base


# 4. Update Knowledge Base
def update_knowledge_base(db: Session,organization_id: uuid.UUID,knowledge_base_id: uuid.UUID,data: KnowledgeBaseUpdate):
    knowledge_base = get_knowledge_base_by_id(db,organization_id,knowledge_base_id)
    updates = data.model_dump(exclude_unset=True)

    if "name" in updates and updates["name"] is not None:
        updates["name"] = updates["name"].strip()

        if not updates["name"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Knowledge base name cannot be empty"
            )
        existing = db.query(KnowledgeBase).filter(
            KnowledgeBase.organization_id == organization_id,
            KnowledgeBase.name == updates["name"],
            KnowledgeBase.id != knowledge_base_id
        ).first()

        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Knowledge base with this name already exists"
            )
    for field, value in updates.items():
        setattr(knowledge_base, field, value)

    try:
        db.commit()
        db.refresh(knowledge_base)

        return knowledge_base

    except Exception:
        db.rollback()
        raise


# 5. Archive Knowledge Base
def archive_knowledge_base(db: Session,organization_id: uuid.UUID,knowledge_base_id: uuid.UUID):
    knowledge_base = get_knowledge_base_by_id(db,organization_id,knowledge_base_id)
    if knowledge_base.status == "ARCHIVED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Knowledge base is already archived"
        )
    try:
        knowledge_base.status = "ARCHIVED"
        db.commit()
        db.refresh(knowledge_base)
        return knowledge_base

    except Exception:
        db.rollback()
        raise


# 6. Delete Knowledge Base
def delete_knowledge_base( db: Session,organization_id: uuid.UUID,knowledge_base_id: uuid.UUID):
    knowledge_base = get_knowledge_base_by_id(db,organization_id,knowledge_base_id)
    try:
        db.delete(knowledge_base)
        db.commit()
    except Exception:
        db.rollback()
        raise