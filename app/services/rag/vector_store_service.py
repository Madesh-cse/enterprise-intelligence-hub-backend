from uuid import UUID
from app.core.chroma import get_document_collection
from app.services.rag.embedding_service import (generate_embeddings,)


def store_document_chunks( organization_id: UUID, knowledge_base_id: UUID, document_id: UUID, chunks: list,) -> int:
    """
    Generate embeddings and store document chunks in ChromaDB.
    """
    if not chunks:
        return 0
    # getting a data from a chunck and generate embeddings for a chunck and store in chromaDB with a metadata
    # and update a collection without changing a ID with upsert()
    texts = [chunk.content  for chunk in chunks]
    embeddings = generate_embeddings(texts)
    collection = get_document_collection()
    metadatas = []
    for chunk in chunks:
        metadatas.append({
            "organization_id": str(organization_id),
            "knowledge_base_id": str(knowledge_base_id),
            "document_id": str(document_id),
            "chunk_index": chunk.chunk_index,
        })
    ids = [ str(chunk.id) for chunk in chunks ]
    collection.upsert(  ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas,)

    return len(ids)
