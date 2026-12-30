from uuid import UUID
from app.core.chroma import get_document_collection


def delete_document_vectors( organization_id: UUID,  document_id: UUID,) -> int:
    """
    Delete all ChromaDB vectors belonging to a document
    within the specified organization.
    """
    collection = get_document_collection()
    # Find vectors belonging to this document and organization.
    existing_vectors = collection.get(
        where={
            "$and": [
                {"organization_id": str(organization_id)},
                {"document_id": str(document_id)},
            ]
        },
        include=[],
    )
    vector_ids = existing_vectors.get("ids", [])

    if not vector_ids:
        return 0
    # Delete the matching vectors.
    collection.delete(ids=vector_ids)
    return len(vector_ids)
