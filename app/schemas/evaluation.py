from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


# Create Evaluation Dataset
class EvaluationDatasetCreate(BaseModel):
    name: str = Field( min_length=3, max_length=255, )
    description: str | None = Field(  default=None,  max_length=2000,)


# Evaluation Dataset Response
class EvaluationDatasetResponse(BaseModel):
    id: UUID
    organization_id: UUID
    knowledge_base_id: UUID
    document_id: UUID
    created_by: UUID | None
    name: str
    description: str | None
    status: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


# Create Evaluation Case
class EvaluationCaseCreate(BaseModel):
    query: str = Field(  min_length=3,  max_length=2000,)
    relevant_chunk_ids: list[UUID] = Field(  min_length=1, )
    relevance_scores: dict[str, int] = Field( default_factory=dict,)


# Update Evaluation Case
class EvaluationCaseUpdate(BaseModel):
    query: str | None = Field( default=None,  min_length=3,  max_length=2000,)
    relevant_chunk_ids: list[UUID] | None = None
    relevance_scores: dict[str, int] | None = None


# Evaluation Case Response
class EvaluationCaseResponse(BaseModel):
    id: UUID
    dataset_id: UUID
    query: str
    relevant_chunk_ids: list[str]
    relevance_scores: dict[str, int]
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
    
    
class SingleQuestionEvaluationRequest(BaseModel):
    document_id: UUID
    question: str = Field( min_length=3, max_length=2000, )
    k: int = Field( default=5,  ge=1,  le=20,)
    

class RetrievalMetricsResponse(BaseModel):
    precision_at_k: float
    recall_at_k: float
    mrr: float
    ndcg_at_k: float
    

class SingleQuestionEvaluationResponse(BaseModel):
    success: bool
    document: dict
    question: str
    document_id: str
    total_corpus_chunks: int
    total_relevant_chunks: int
    retrieved_chunks: int
    k: int
    metrics: RetrievalMetricsResponse
    evaluation_method: str
    relevance_threshold: int | None = None
