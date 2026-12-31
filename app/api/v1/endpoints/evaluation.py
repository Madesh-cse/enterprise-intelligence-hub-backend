from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.dependencies.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.evaluation import ( SingleQuestionEvaluationRequest, SingleQuestionEvaluationResponse,)
from app.services.document.document_service import ( get_documents, get_document_by_id,)
from app.services.rag.evaluation.evaluation_service import ( evaluate_single_question,)


router = APIRouter(
    prefix="/knowledge-bases/{knowledge_base_id}/evaluation",
    tags=["AI Evaluation"],
)


# Organization authorization
def get_organization_id(current_user: User) -> UUID:
    membership = (
        current_user.memberships[0]
        if current_user.memberships
        else None
    )
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization membership required.",
        )

    return membership.organization_id


# List evaluation documents
@router.get("/documents")
def get_evaluation_documents(  knowledge_base_id: UUID, db: Session = Depends(get_db),current_user: User = Depends(get_current_user),):
    organization_id = get_organization_id(current_user)
    documents = get_documents(
        db=db,
        knowledge_base_id=knowledge_base_id,
        organization_id=organization_id,
    )
    return {
        "success": True,
        "total": len(documents),
        "documents": [
            {
                "id": str(document.id),
                "filename": document.original_filename,
                "file_type": document.file_type,
                "status": document.status,
                "file_size": document.file_size,
                "created_at": document.created_at,
            }
            for document in documents
        ],
    }


# AI-based single-question retrieval evaluation
@router.post("/run-question",response_model=SingleQuestionEvaluationResponse,)
def run_single_question_evaluation( knowledge_base_id: UUID,  data: SingleQuestionEvaluationRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user),):
    organization_id = get_organization_id(current_user)
    # Validate document ownership and knowledge-base association
    document = get_document_by_id(
        db=db,
        document_id=data.document_id,
        knowledge_base_id=knowledge_base_id,
        organization_id=organization_id,
    )

    if document.status != "READY":
        raise HTTPException(  status_code=status.HTTP_400_BAD_REQUEST,  detail="Document must be READY before evaluation.", )
    try:
        result = evaluate_single_question(
            db=db,
            organization_id=organization_id,
            knowledge_base_id=knowledge_base_id,
            document_id=data.document_id,
            question=data.question,
            k=data.k,
        )

    except ValueError as error:
        raise HTTPException(  status_code=status.HTTP_400_BAD_REQUEST,  detail=str(error), ) from error

    return {
        "success": True,
        "document": {
            "id": str(document.id),
            "filename": document.original_filename,
        },
        **result,
    }
