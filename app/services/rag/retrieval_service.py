from uuid import UUID
from app.services.rag.semantic_search_service import semantic_search

def retrieve_context( query: str, organization_id: UUID, knowledge_base_id: UUID, top_k: int = 5,document_id: UUID | None = None,) -> dict:
    results = semantic_search(
        query=query,
        organization_id=organization_id,
        knowledge_base_id=knowledge_base_id,
        document_id=document_id,
        top_k=top_k,
    )
    sources = []
    for result in results:
        sources.append({
            "chunk_id": result["chunk_id"],
            "document_id": result["metadata"]["document_id"],
            "chunk_index": result["metadata"]["chunk_index"],
            "content": result["content"],
            "distance": result["distance"],
        })

    context = "\n\n".join(
        source["content"] for source in sources
    )

    return {
        "query": query,
        "context": context,
        "sources": sources,
        "total_chunks": len(sources),
    }
