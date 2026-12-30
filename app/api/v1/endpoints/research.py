from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.dependencies.auth import get_current_user
from app.dependencies.database import get_db
from app.models.user import User
from app.models.membership import Membership
from app.models.knowledge_base import KnowledgeBase
from app.schemas.research import ResearchRequest, ResearchResponse
from app.services.research.research_orchestrator import ( orchestrate_research,)


router = APIRouter(  prefix="/research",  tags=["Autonomous Research"],)


def get_current_membership(  db: Session,  current_user: User,) -> Membership:
    membership = (
        db.query(Membership)
        .filter(Membership.user_id == current_user.id)
        .first()
    )
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not belong to an organization.",
        )

    return membership



# Autonomous Research Endpoint
@router.post( "/run", response_model=ResearchResponse, status_code=status.HTTP_200_OK,)
def run_autonomous_research(  data: ResearchRequest,  db: Session = Depends(get_db),  current_user: User = Depends(get_current_user),):
    #authenticated user's organization
    membership = get_current_membership( db=db, current_user=current_user,)
    organization_id = membership.organization_id
    knowledge_base = (
        db.query(KnowledgeBase)
        .filter(
            KnowledgeBase.id == data.knowledge_base_id,
            KnowledgeBase.organization_id == organization_id,
        )
        .first()
    )
    if not knowledge_base:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found.",
        )
    try:
        result = orchestrate_research(
            question=data.question,
            organization_id=organization_id,
            knowledge_base_id=data.knowledge_base_id,
            internal_top_k=data.internal_top_k,
            web_max_results=data.web_max_results,
            relevance_threshold=data.relevance_threshold,
        )

        return result

    except ValueError as exc:
        raise HTTPException( status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc),) from exc

    except Exception as exc:
        raise HTTPException( status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Research execution failed. Please try again.", ) from exc
