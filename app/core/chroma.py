import chromadb
from pathlib import Path

# storage directory
CHROMA_STORAGE_PATH = Path("storage/chroma")
CHROMA_STORAGE_PATH.mkdir( parents=True, exist_ok=True,)
# Initialize persistent ChromaDB client
chroma_client = chromadb.PersistentClient(path=str(CHROMA_STORAGE_PATH))
print(
    f"[BACKEND CHROMA PATH] "
    f"{CHROMA_STORAGE_PATH.resolve()}"
)
COLLECTION_NAME = "eih_document_chunks"


def get_document_collection():
    """
    Get or create the EIH document chunks collection.
    """
    collection = chroma_client.get_or_create_collection( name=COLLECTION_NAME,
        metadata={
            "description": "EIH enterprise document embeddings",
            "hnsw:space": "cosine",
        },
    )

    return collection
