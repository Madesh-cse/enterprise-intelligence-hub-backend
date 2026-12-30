
from uuid import UUID

from app.core.chroma import get_document_collection
from app.services.rag.embedding_service import generate_embedding
from app.services.rag.reranking_service import rerank_documents
from app.core.config import settings


def semantic_search(
    query: str,
    organization_id: UUID,
    knowledge_base_id: UUID,
    top_k: int = 5,
    candidate_top_k: int | None = None,
) -> list[dict]:

    print("\n" + "=" * 60)
    print("EIH SEMANTIC SEARCH DEBUG STARTED")
    print("=" * 60)

    # 1. Validate inputs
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

    print("\n[1] SEARCH INPUT")
    print("Query:", query)
    print("Organization ID:", organization_id)
    print("Knowledge Base ID:", knowledge_base_id)
    print("Final Top K:", top_k)
    print("Candidate Top K:", candidate_top_k)

    # 2. Generate query embedding
    print("\n[2] GENERATING QUERY EMBEDDING")

    query_embedding = generate_embedding(query)

    print("Embedding generated successfully")
    print("Embedding dimensions:", len(query_embedding))

    # 3. Get ChromaDB collection
    print("\n[3] CONNECTING TO CHROMADB")

    collection = get_document_collection()

    print("Collection name:", collection.name)
    print("Total stored chunks:", collection.count())

    # 4. Perform organization-scoped vector search
    print("\n[4] EXECUTING VECTOR SEARCH")

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=candidate_top_k,
        where={
            "$and": [
                {"organization_id": str(organization_id)},
                {"knowledge_base_id": str(knowledge_base_id)},
            ]
        },
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    result_ids = results.get("ids", [[]])[0] or []
    result_documents = results.get("documents", [[]])[0] or []
    result_metadatas = results.get("metadatas", [[]])[0] or []
    result_distances = results.get("distances", [[]])[0] or []

    print("Retrieved candidate chunks:", len(result_ids))

    if not result_ids:
        print("\nWARNING: No chunks found.")
        print("Check document indexing and metadata filters.")
        print("=" * 60)
        return []

    # 5. Build search results
    search_results = []

    for index, chunk_id in enumerate(result_ids):

        document = {
            "chunk_id": chunk_id,
            "content": result_documents[index],
            "metadata": result_metadatas[index],
            "distance": result_distances[index],
        }

        search_results.append(document)

        print(f"\nCandidate {index + 1}")
        print("Chunk ID:", chunk_id)
        print("Document ID:", document["metadata"].get("document_id"))
        print("Chunk Index:", document["metadata"].get("chunk_index"))
        print("Cosine Distance:", document["distance"])
        print("Content Preview:", document["content"][:200])

    # 6. Apply cosine distance threshold
    max_cosine_distance = settings.RAG_MAX_COSINE_DISTANCE

    print("\n[5] COSINE DISTANCE FILTERING")
    print("Configured maximum distance:", max_cosine_distance)
    print("Chunks before filtering:", len(search_results))

    filtered_results = [
        result
        for result in search_results
        if result["distance"] is not None
        and result["distance"] <= max_cosine_distance
    ]

    print("Chunks after filtering:", len(filtered_results))
    print(
        "Chunks rejected:",
        len(search_results) - len(filtered_results),
    )

    if not filtered_results:
        print("\nWARNING: All candidates rejected by distance threshold.")

        if search_results:
            print(
                "Observed minimum distance:",
                min(
                    result["distance"]
                    for result in search_results
                    if result["distance"] is not None
                )
                if any(
                    result["distance"] is not None
                    for result in search_results
                )
                else "Unavailable",
            )

        print("Review RAG_MAX_COSINE_DISTANCE.")
        print("=" * 60)
        return []

    # 7. Reranking
    print("\n[6] OPENAI RERANKING STARTED")
    print("Candidates sent for reranking:", len(filtered_results))

    ranked_results = rerank_documents(
        query=query,
        documents=filtered_results,
        top_n=top_k,
    )

    print("Reranking completed")
    print("Final chunks:", len(ranked_results))

    for index, result in enumerate(ranked_results, start=1):
        print(f"\nRank {index}")
        print("Chunk ID:", result["chunk_id"])
        print("Document ID:", result["metadata"].get("document_id"))
        print("Cosine Distance:", result["distance"])
        print("Relevance Score:", result.get("relevance_score"))
        print("Relevance Reason:", result.get("relevance_reason"))

    print("\n" + "=" * 60)
    print("EIH SEMANTIC SEARCH DEBUG COMPLETED")
    print("=" * 60)

    return ranked_results
