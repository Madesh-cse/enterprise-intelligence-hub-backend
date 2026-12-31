
from typing import TypedDict


class RetrievalEvaluationCase(TypedDict):
    document_id: str
    query: str
    relevant_chunk_ids: list[str]
    relevance_scores: dict[str, int]


# AdaptRAG document
ADAPTRAG_DOCUMENT_ID = "0109a0d6-4cf1-46b5-bc90-dc909661a02e"

# Northstar testing document
NORTHSTAR_DOCUMENT_ID = "d9ca126e-ccb7-4f23-8e3d-4c763b080a4b"


EVALUATION_DATASET: list[RetrievalEvaluationCase] = [

    # AdaptRAG evaluation cases
    {
        "document_id": ADAPTRAG_DOCUMENT_ID,
        "query": "How does AdaptRAG combine dense and sparse retrieval?",
        "relevant_chunk_ids": [
            "55f0c611-ff7a-4184-95f8-fbfcd194d0d7",
            "7d6d87b6-7a88-454b-b178-ed3995313378",
        ],
        "relevance_scores": {
            "55f0c611-ff7a-4184-95f8-fbfcd194d0d7": 3,
            "7d6d87b6-7a88-454b-b178-ed3995313378": 3,
            "b860d4cb-117b-4cda-8e58-90d1e96126fd": 1,
        },
    },
    {
        "document_id": ADAPTRAG_DOCUMENT_ID,
        "query": "When does AdaptRAG abstain instead of generating an answer?",
        "relevant_chunk_ids": [
            "e0857d72-9e18-467c-8983-60aa6094ff36",
            "d418f92c-bb0e-4628-9497-0dc82f1c89f2",
        ],
        "relevance_scores": {
            "e0857d72-9e18-467c-8983-60aa6094ff36": 3,
            "d418f92c-bb0e-4628-9497-0dc82f1c89f2": 2,
            "6f666c4f-89f7-44f2-9a53-030327798342": 1,
        },
    },
    {
        "document_id": ADAPTRAG_DOCUMENT_ID,
        "query": "What experimental results does AdaptRAG achieve?",
        "relevant_chunk_ids": [
            "4570b4fa-cb98-4014-901a-22f60aedd89d",
            "3ca7b516-207d-4f06-a6f1-48429b5de192",
        ],
        "relevance_scores": {
            "4570b4fa-cb98-4014-901a-22f60aedd89d": 3,
            "3ca7b516-207d-4f06-a6f1-48429b5de192": 2,
            "52cb93c3-5ec9-48f5-9fc9-1a78c65c4956": 1,
        },
    },

    # Northstar evaluation cases will be added
    # after verifying their exact chunk relevance labels.
]
