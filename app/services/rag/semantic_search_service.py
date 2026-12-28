from uuid import UUID
from app.core.chroma import get_document_collection
from app.services.rag.embedding_service import generate_embedding


def semantic_search( query: str, organization_id: UUID, knowledge_base_id: UUID, top_k: int = 5,) -> list[dict]:
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")
    if top_k < 1:
        raise ValueError("top_k must be greater than zero.")
    #Generate embedding for the user's question, get the collection and search the document with authorized Id
    #document and organization id and performa simialarity search in formate order
    query_embedding = generate_embedding(query)
    collection = get_document_collection()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={
            "$and": [
                {"organization_id": str(organization_id)},
                {"knowledge_base_id": str(knowledge_base_id)},
            ]
        },
        include=[ "documents", "metadatas", "distances", ],
    )
    search_results = []
    for i in range(len(results["ids"][0])):
        search_results.append({
            "chunk_id": results["ids"][0][i],
            "content": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i],
        })

    return search_results
