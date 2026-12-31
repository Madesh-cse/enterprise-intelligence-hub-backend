
from uuid import uuid4

import pytest

from app.services.rag.evaluation import evaluation_service


def test_evaluate_retrieval_returns_metrics(monkeypatch):
    organization_id = uuid4()
    knowledge_base_id = uuid4()
    document_id = uuid4()

    test_dataset = [
        {
            "document_id": str(document_id),
            "query": "What is hybrid retrieval?",
            "relevant_chunk_ids": ["chunk_1", "chunk_2"],
            "relevance_scores": {
                "chunk_1": 3,
                "chunk_2": 2,
                "chunk_3": 1,
            },
        }
    ]

    monkeypatch.setattr(
        evaluation_service,
        "EVALUATION_DATASET",
        test_dataset,
    )

    captured_arguments = {}

    def mock_semantic_search(**kwargs):
        captured_arguments.update(kwargs)

        return [
            {"chunk_id": "chunk_1"},
            {"chunk_id": "chunk_3"},
            {"chunk_id": "chunk_2"},
        ]

    monkeypatch.setattr(
        evaluation_service,
        "semantic_search",
        mock_semantic_search,
    )

    result = evaluation_service.evaluate_retrieval(
        organization_id=organization_id,
        knowledge_base_id=knowledge_base_id,
        document_id=document_id,
        k=3,
    )

    assert result["document_id"] == str(document_id)
    assert result["total_queries"] == 1
    assert result["k"] == 3

    assert result["metrics"]["precision_at_k"] == pytest.approx(2 / 3)
    assert result["metrics"]["recall_at_k"] == pytest.approx(1.0)
    assert result["metrics"]["mrr"] == pytest.approx(1.0)
    assert result["metrics"]["ndcg_at_k"] > 0

    assert len(result["results"]) == 1
    assert result["results"][0]["retrieved_count"] == 3

    # Verify document-specific retrieval filtering.
    assert captured_arguments["organization_id"] == organization_id
    assert captured_arguments["knowledge_base_id"] == knowledge_base_id
    assert captured_arguments["document_id"] == document_id
    assert captured_arguments["top_k"] == 3


def test_evaluate_retrieval_rejects_invalid_k():
    with pytest.raises(ValueError):
        evaluation_service.evaluate_retrieval(
            organization_id=uuid4(),
            knowledge_base_id=uuid4(),
            document_id=uuid4(),
            k=0,
        )


def test_evaluate_retrieval_handles_empty_dataset(monkeypatch):
    monkeypatch.setattr(
        evaluation_service,
        "EVALUATION_DATASET",
        [],
    )

    document_id = uuid4()

    result = evaluation_service.evaluate_retrieval(
        organization_id=uuid4(),
        knowledge_base_id=uuid4(),
        document_id=document_id,
        k=5,
    )

    assert result["document_id"] == str(document_id)
    assert result["total_queries"] == 0
    assert result["k"] == 5
    assert result["metrics"] == {}
    assert result["results"] == []
