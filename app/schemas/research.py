from typing import Any, Literal
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict

class ResearchRequest(BaseModel):
    question: str = Field( min_length=10,  max_length=5000,  description="Research question submitted by the user.")
    knowledge_base_id: UUID = Field( description="Knowledge base used for internal research.")
    internal_top_k: int = Field( default=5, ge=1, le=20, )
    web_max_results: int = Field(   default=5,   ge=1,   le=10,)
    relevance_threshold: int = Field(  default=50,  ge=0,  le=100,)


# Research Plan
class ResearchTaskResponse(BaseModel):
    task_id: int
    title: str
    description: str
    research_type: Literal[ "internal", "web", "both"]
    priority: Literal[ "high", "medium", "low" ]


class ResearchExecutionSummary(BaseModel):
    total_tasks: int
    total_collected_evidence: int
    total_relevant_evidence: int
    total_irrelevant_evidence: int
    total_synthesis_sources: int


class ResearchFindingResponse(BaseModel):
    title: str
    claim: str
    explanation: str
    supporting_evidence_ids: list[str]


class ResearchRecommendationResponse(BaseModel):
    recommendation: str
    rationale: str
    supporting_evidence_ids: list[str]



class ConflictingEvidenceResponse(BaseModel):
    description: str
    evidence_ids: list[str]



class ResearchSourceResponse(BaseModel):
    evidence_id: str
    source_type: Literal["internal", "web"]
    source_label: str | None = None
    title: str | None = None
    url: str | None = None
    document_id: str | None = None
    chunk_id: str | None = None



class ResearchReportResponse(BaseModel):
    task_title: str
    executive_summary: str
    key_findings: list[ResearchFindingResponse]
    recommendations: list[ResearchRecommendationResponse]
    knowledge_gaps: list[str]
    conflicting_evidence: list[ConflictingEvidenceResponse]
    sources: list[ResearchSourceResponse]
    total_sources: int


class ResearchResponse(BaseModel):
    original_question: str
    research_objective: str
    expected_output: str
    research_plan: list[ResearchTaskResponse]
    execution_summary: ResearchExecutionSummary
    task_results: list[dict[str, Any]]
    final_report: ResearchReportResponse
    model_config = ConfigDict(from_attributes=True)
