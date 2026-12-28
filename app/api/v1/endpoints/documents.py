from uuid import UUID
from fastapi import (APIRouter,Depends,File,UploadFile,status,)
from sqlalchemy.orm import Session
from app.dependencies.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.document import DocumentResponse
from io import BytesIO
from urllib.parse import quote
from fastapi.responses import StreamingResponse
from app.schemas.document import DocumentListResponse
from app.services.document.document_service import upload_document,get_documents,get_document_file,get_document_by_id,delete_document


router = APIRouter(
    prefix="/knowledge-bases/{knowledge_base_id}/documents",
    tags=["Documents"],
)


@router.post("",response_model=DocumentResponse,status_code=status.HTTP_201_CREATED,)
async def upload_document_endpoint(
    knowledge_base_id: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Resolve the user's organization membership.
    membership = (
        current_user.memberships[0]
        if current_user.memberships
        else None
    )
    if not membership:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=403,
            detail="You do not belong to an organization.",
        )

    # Only organization owners and admins can upload documents.
    if membership.role not in {"ORGANIZATION_OWNER", "ADMIN"}:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to upload documents.",
        )
    return await upload_document(
        db=db,
        file=file,
        knowledge_base_id=knowledge_base_id,
        organization_id=membership.organization_id,
        uploaded_by=current_user.id,
    )


# List the document endpoints
@router.get("", response_model=DocumentListResponse,)
def list_documents_endpoint(knowledge_base_id: UUID,db: Session = Depends(get_db),current_user: User = Depends(get_current_user),):
    membership = (
        current_user.memberships[0]
        if current_user.memberships
        else None
    )

    if not membership:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Organization membership required.",)
    documents = get_documents(
        db=db,
        knowledge_base_id=knowledge_base_id,
        organization_id=membership.organization_id,
    )

    return {
        "total": len(documents),
        "documents": documents,
    }
    
# get the documents details
@router.get("/{document_id}",response_model=DocumentResponse,)
def document_details_endpoint(
    knowledge_base_id: UUID,
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    membership = (
        current_user.memberships[0]
        if current_user.memberships
        else None
    )
    if not membership:
        from fastapi import HTTPException
        raise HTTPException(status_code=403,detail="Organization membership required.",)
    return get_document_by_id(
        db=db,
        document_id=document_id,
        knowledge_base_id=knowledge_base_id,
        organization_id=membership.organization_id,
    )
    
    
# Download Documents endpoints
@router.get("/{document_id}/download",)
def download_document_endpoint(
    knowledge_base_id: UUID,
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    membership = (
        current_user.memberships[0]
        if current_user.memberships
        else None
    )
    if not membership:
        from fastapi import HTTPException
        raise HTTPException(status_code=403,detail="Organization membership required.",)
    document, content = get_document_file(
        db=db,
        document_id=document_id,
        knowledge_base_id=knowledge_base_id,
        organization_id=membership.organization_id,
    )
    filename = quote(document.original_filename)
    return StreamingResponse(
        BytesIO(content),
        media_type=document.mime_type,
        headers={
            "Content-Disposition": (
                f"attachment; filename*=UTF-8''{filename}"
            )
        },
    )
    

# Delete endpoints

@router.delete("/{document_id}",status_code=status.HTTP_204_NO_CONTENT,)
def delete_document_endpoint(
    knowledge_base_id: UUID,
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from fastapi import HTTPException
    membership = (
        current_user.memberships[0]
        if current_user.memberships
        else None
    )
    if not membership:
        raise HTTPException(
            status_code=403,
            detail="Organization membership required.",
        )
    if membership.role not in {"ORGANIZATION_OWNER", "ADMIN"}:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to delete documents.",
        )

    delete_document(
        db=db,
        document_id=document_id,
        knowledge_base_id=knowledge_base_id,
        organization_id=membership.organization_id,
    )
