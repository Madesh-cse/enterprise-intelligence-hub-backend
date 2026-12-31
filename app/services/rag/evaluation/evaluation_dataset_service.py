import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.evaluation_dataset import EvaluationDataset
from app.models.evaluation_case import EvaluationCase
from app.models.knowledge_base import KnowledgeBase
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.schemas.evaluation import ( EvaluationDatasetCreate, EvaluationCaseCreate, EvaluationCaseUpdate,)

#Validate Document Ownership

def validate_evaluation_document(db: Session,  organization_id: uuid.UUID,  knowledge_base_id: uuid.UUID,  document_id: uuid.UUID,):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.organization_id == organization_id,
        Document.knowledge_base_id == knowledge_base_id,
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found in this knowledge base.",
        )

    return document


# Create Evaluation Dataset

def create_evaluation_dataset(db: Session,organization_id: uuid.UUID,  knowledge_base_id: uuid.UUID,  document_id: uuid.UUID,  created_by: uuid.UUID, data: EvaluationDatasetCreate,):
    knowledge_base = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == knowledge_base_id,
        KnowledgeBase.organization_id == organization_id,
    ).first()

    if not knowledge_base:
        raise HTTPException( status_code=status.HTTP_404_NOT_FOUND,detail="Knowledge base not found.",)
    validate_evaluation_document( db, organization_id, knowledge_base_id, document_id,)
    name = data.name.strip()
    if not name:
        raise HTTPException(  status_code=status.HTTP_400_BAD_REQUEST,  detail="Evaluation dataset name cannot be empty.", )

    existing = db.query(EvaluationDataset).filter(
        EvaluationDataset.organization_id == organization_id,
        EvaluationDataset.document_id == document_id,
        EvaluationDataset.name == name,
    ).first()

    if existing:
        raise HTTPException( status_code=status.HTTP_409_CONFLICT, detail="An evaluation dataset with this name already exists for this document.", )

    dataset = EvaluationDataset(
        organization_id=organization_id,
        knowledge_base_id=knowledge_base_id,
        document_id=document_id,
        created_by=created_by,
        name=name,
        description=data.description,
    )

    try:
        db.add(dataset)
        db.commit()
        db.refresh(dataset)
        return dataset

    except Exception:
        db.rollback()
        raise


# Evaluation dataset

def get_evaluation_datasets(  db: Session, organization_id: uuid.UUID, document_id: uuid.UUID,):
    return db.query(EvaluationDataset).filter(
        EvaluationDataset.organization_id == organization_id,
        EvaluationDataset.document_id == document_id,
        EvaluationDataset.status == "ACTIVE",
    ).order_by(
        EvaluationDataset.created_at.desc()
    ).all()


#Get Dataset by ID

def get_evaluation_dataset_by_id( db: Session, organization_id: uuid.UUID, dataset_id: uuid.UUID,):
    dataset = db.query(EvaluationDataset).filter(
        EvaluationDataset.id == dataset_id,
        EvaluationDataset.organization_id == organization_id,
    ).first()

    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Evaluation dataset not found.", )

    return dataset

#Validate Relevant Chunks

def validate_relevant_chunks( db: Session, organization_id: uuid.UUID,  document_id: uuid.UUID,  relevant_chunk_ids: list[uuid.UUID],  relevance_scores: dict[str, int],):
    if len(relevant_chunk_ids) != len(set(relevant_chunk_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Duplicate relevant chunk IDs are not allowed.",
        )

    valid_chunks = db.query(DocumentChunk.id).filter(
        DocumentChunk.organization_id == organization_id,
        DocumentChunk.document_id == document_id,
        DocumentChunk.id.in_(relevant_chunk_ids),
    ).all()

    valid_chunk_ids = {row[0] for row in valid_chunks}
    requested_chunk_ids = set(relevant_chunk_ids)

    if valid_chunk_ids != requested_chunk_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more relevant chunks do not belong to the selected document.",
        )

    relevant_ids_as_strings = {
        str(chunk_id) for chunk_id in relevant_chunk_ids
    }

    for chunk_id, score in relevance_scores.items():
        if chunk_id not in relevant_ids_as_strings:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Relevance scores must reference relevant chunks only.",
            )

        if score not in (1, 2, 3):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Relevance scores must be between 1 and 3.",
            )

# 6. Add Evaluation Case

def create_evaluation_case( db: Session, organization_id: uuid.UUID, dataset_id: uuid.UUID, data: EvaluationCaseCreate,):
    dataset = get_evaluation_dataset_by_id(  db,  organization_id,  dataset_id,)
    relevant_chunk_ids = data.relevant_chunk_ids
    relevance_scores = data.relevance_scores
    validate_relevant_chunks(
        db=db,
        organization_id=organization_id,
        document_id=dataset.document_id,
        relevant_chunk_ids=relevant_chunk_ids,
        relevance_scores=relevance_scores,
    )

    case = EvaluationCase(
        dataset_id=dataset.id,
        query=data.query.strip(),
        relevant_chunk_ids=[
            str(chunk_id) for chunk_id in relevant_chunk_ids
        ],
        relevance_scores=relevance_scores,
    )

    try:
        db.add(case)
        db.commit()
        db.refresh(case)
        return case

    except Exception:
        db.rollback()
        raise

#List Evaluation Cases

def get_evaluation_cases( db: Session, organization_id: uuid.UUID, dataset_id: uuid.UUID,):
    get_evaluation_dataset_by_id( db, organization_id, dataset_id,)
    return db.query(EvaluationCase).filter( EvaluationCase.dataset_id == dataset_id,).order_by(
        EvaluationCase.created_at.asc()
    ).all()


#  Update Evaluation Case

def update_evaluation_case( db: Session, organization_id: uuid.UUID, dataset_id: uuid.UUID, case_id: uuid.UUID, data: EvaluationCaseUpdate,):
    dataset = get_evaluation_dataset_by_id( db, organization_id, dataset_id, )

    case = db.query(EvaluationCase).filter(
        EvaluationCase.id == case_id,
        EvaluationCase.dataset_id == dataset_id,
    ).first()

    if not case:
        raise HTTPException( status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation case not found.",)
    updates = data.model_dump(exclude_unset=True)
    query = updates.get("query", case.query)
    if query is not None:
        query = query.strip()
        if not query:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Evaluation query cannot be empty.",
            )

    relevant_chunk_ids = updates.get(
        "relevant_chunk_ids",
        [uuid.UUID(value) for value in case.relevant_chunk_ids],
    )

    relevance_scores = updates.get( "relevance_scores", case.relevance_scores, )
    if relevant_chunk_ids is None:
        relevant_chunk_ids = [
            uuid.UUID(value) for value in case.relevant_chunk_ids
        ]

    if relevance_scores is None:
        relevance_scores = {}

    validate_relevant_chunks(
        db=db,
        organization_id=organization_id,
        document_id=dataset.document_id,
        relevant_chunk_ids=relevant_chunk_ids,
        relevance_scores=relevance_scores,
    )

    case.query = query
    case.relevant_chunk_ids = [
        str(chunk_id) for chunk_id in relevant_chunk_ids
    ]
    case.relevance_scores = relevance_scores

    try:
        db.commit()
        db.refresh(case)
        return case

    except Exception:
        db.rollback()
        raise

#Delete Evaluation Case

def delete_evaluation_case(  db: Session,  organization_id: uuid.UUID,  dataset_id: uuid.UUID,  case_id: uuid.UUID,):
    get_evaluation_dataset_by_id( db, organization_id, dataset_id,)
    case = db.query(EvaluationCase).filter(
        EvaluationCase.id == case_id,
        EvaluationCase.dataset_id == dataset_id,
    ).first()
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation case not found.",
        )

    try:
        db.delete(case)
        db.commit()

    except Exception:
        db.rollback()
        raise
