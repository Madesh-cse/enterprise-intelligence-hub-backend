from uuid import UUID
from app.services.rag.semantic_search_service import semantic_search
from app.services.research.research_planner import ResearchTask

def research_internal_task( task: ResearchTask, organization_id: UUID, knowledge_base_id: UUID, top_k: int = 5,) -> dict:
    """
    Retrieve relevant internal document evidence
    for an individual research task.
    """
    if task.research_type not in ("internal", "both"):
        raise ValueError(  "This research task does not require internal research." )

    if top_k < 1:
        raise ValueError("top_k must be greater than zero.")

    # Build a focused search query from the research task.
    search_query = (f"{task.title}. {task.description}")
    # Reuse the existing organization-scoped semantic search.
    results = semantic_search( query=search_query,organization_id=organization_id,knowledge_base_id=knowledge_base_id,  top_k=top_k, )
    evidence = []
    for index, result in enumerate(results, start=1):
        metadata = result.get("metadata", {})
        evidence.append(
            {
                "evidence_id": index,
                "source_label": f"Internal Source {index}",
                "document_id": metadata.get("document_id"),
                "chunk_id": result["chunk_id"],
                "chunk_index": metadata.get("chunk_index"),
                "content": result["content"],
                "distance": result["distance"],
                "source_type": "internal",
            }
        )

    return {
        "task_id": task.task_id,
        "task_title": task.title,
        "research_type": "internal",
        "total_evidence": len(evidence),
        "evidence": evidence,
    }
