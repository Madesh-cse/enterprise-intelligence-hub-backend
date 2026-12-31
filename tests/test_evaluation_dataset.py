
from app.services.rag.evaluation.evaluation_dataset import (
    EVALUATION_DATASET,
)


def test_evaluation_dataset_not_empty():
    assert len(EVALUATION_DATASET) > 0


def test_evaluation_cases_have_required_fields():
    for case in EVALUATION_DATASET:
        assert case["query"].strip()
        assert case["relevant_chunk_ids"]
        assert case["relevance_scores"]


def test_relevance_scores_are_valid():
    for case in EVALUATION_DATASET:
        for score in case["relevance_scores"].values():
            assert isinstance(score, int)
            assert 0 <= score <= 3


def test_relevant_chunks_have_relevance_scores():
    for case in EVALUATION_DATASET:
        for chunk_id in case["relevant_chunk_ids"]:
            assert chunk_id in case["relevance_scores"]
            assert case["relevance_scores"][chunk_id] > 0
