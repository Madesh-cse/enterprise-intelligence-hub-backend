
from uuid import UUID

from app.core.chroma import get_document_collection
from app.core.config import settings
from app.services.rag.embedding_service import generate_embedding
from app.services.rag.reranking_service import rerank_documents


def semantic_search(
    query: str,
    organization_id: UUID,
    knowledge_base_id: UUID,
    top_k: int = 5,
    candidate_top_k: int | None = None,
    document_id: UUID | None = None,
) -> list[dict]:

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be greater than zero.")

    if candidate_top_k is None:
        candidate_top_k = max(top_k * 3, 15)

    if candidate_top_k < top_k:
        raise ValueError(
            "candidate_top_k must be greater than or equal to top_k."
        )

    # Step 1: Generate query embedding
    query_embedding = generate_embedding(query)

    # Step 2: Get ChromaDB collection
    collection = get_document_collection()

    print("\n========== CHROMADB COLLECTION DEBUG ==========")
    print("Collection name:", collection.name)
    print("Total collection count:", collection.count())
    print("Query:", query)
    print("Embedding dimensions:", len(query_embedding))
    print("================================================\n")

    # Step 3: Inspect stored metadata
    debug_data = collection.get(
        limit=10,
        include=["metadatas"],
    )

    print("\n========== CHROMADB STORED METADATA ==========")

    stored_ids = debug_data.get("ids", [])
    stored_metadatas = debug_data.get("metadatas", []) or []

    for index, metadata in enumerate(stored_metadatas):
        print(f"\nChunk ID: {stored_ids[index]}")
        print("Metadata:", metadata)

    print("==============================================\n")

    # Step 4: Test unfiltered vector search
    unfiltered_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(candidate_top_k, collection.count()),
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    print("\n========== UNFILTERED VECTOR SEARCH ==========")
    print("IDs:", unfiltered_results.get("ids"))
    print("Metadata:", unfiltered_results.get("metadatas"))
    print("Distances:", unfiltered_results.get("distances"))
    print("==============================================\n")

    # Step 5: Build tenant-isolated metadata filters
    filters = [
        {"organization_id": str(organization_id)},
        {"knowledge_base_id": str(knowledge_base_id)},
    ]

    if document_id is not None:
        filters.append(
            {"document_id": str(document_id)}
        )

    print("\n========== SEARCH FILTER DEBUG ==========")
    print("Organization ID:", str(organization_id))
    print("Knowledge Base ID:", str(knowledge_base_id))
    print("Document ID:", str(document_id) if document_id else None)
    print("Filters:", filters)
    print("=========================================\n")

    # Step 6: Filtered vector search
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(candidate_top_k, collection.count()),
        where={"$and": filters},
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    print("\n========== FILTERED VECTOR SEARCH ==========")
    print("Raw retrieved IDs:", results.get("ids"))
    print("Raw retrieved metadata:", results.get("metadatas"))
    print("Raw distances:", results.get("distances"))
    print("============================================\n")

    result_ids = results.get("ids", [[]])[0] or []
    result_documents = results.get("documents", [[]])[0] or []
    result_metadatas = results.get("metadatas", [[]])[0] or []
    result_distances = results.get("distances", [[]])[0] or []

    if not result_ids:
        print(
            "DEBUG RESULT: Filtered search returned zero chunks."
        )
        return []

    # Step 7: Build search results
    search_results = []

    for index, chunk_id in enumerate(result_ids):
        search_results.append({
            "chunk_id": chunk_id,
            "content": result_documents[index],
            "metadata": result_metadatas[index],
            "distance": result_distances[index],
        })

    # Step 8: Apply cosine distance threshold
    max_cosine_distance = settings.RAG_MAX_COSINE_DISTANCE

    filtered_results = [
        result
        for result in search_results
        if result["distance"] is not None
        and result["distance"] <= max_cosine_distance
    ]

    print("\n========== DISTANCE FILTER DEBUG ==========")
    print("Chunks before distance filtering:", len(search_results))
    print("Chunks after distance filtering:", len(filtered_results))
    print("Maximum cosine distance:", max_cosine_distance)

    for result in search_results:
        print(
            f"Chunk: {result['chunk_id']} | "
            f"Distance: {result['distance']} | "
            f"Accepted: {result in filtered_results}"
        )

    print("===========================================\n")

    if not filtered_results:
        return []

    # Step 9: Rerank retrieved documents
    ranked_results = rerank_documents(
        query=query,
        documents=filtered_results,
        top_n=top_k,
    )

    print("\n========== RERANKING DEBUG ==========")
    print("Final retrieved chunks:", len(ranked_results))
    print("=====================================\n")

    return ranked_results
