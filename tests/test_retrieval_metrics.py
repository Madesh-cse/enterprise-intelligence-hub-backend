from app.services.rag.evaluation.retrieval_metrics import precision_at_k
from app.services.rag.evaluation.retrieval_metrics import recall_at_k
from app.services.rag.evaluation.retrieval_metrics import mean_reciprocal_rank
from app.services.rag.evaluation.retrieval_metrics import ndcg_at_k

def test_precision_at_k():
    retrieved_ids = ["chunk_1", "chunk_2", "chunk_3", "chunk_4", "chunk_5"]
    relevant_ids = {
        "chunk_1",
        "chunk_2",
        "chunk_4",
        "chunk_6",
    }
    result = precision_at_k(
        retrieved_ids=retrieved_ids,
        relevant_ids=relevant_ids,
        k=5,
    )
    assert result == 0.6


def test_precision_at_k_with_no_relevant_chunks():
    retrieved_ids = ["chunk_1", "chunk_2"]

    result = precision_at_k(
        retrieved_ids=retrieved_ids,
        relevant_ids=set(),
        k=2,
    )

    assert result == 0.0



def test_recall_at_k():
    retrieved_ids = [
        "chunk_1",
        "chunk_2",
        "chunk_3",
        "chunk_4",
        "chunk_5",
    ]

    relevant_ids = {
        "chunk_1",
        "chunk_2",
        "chunk_4",
        "chunk_6",
        "chunk_7",
    }

    result = recall_at_k(
        retrieved_ids=retrieved_ids,
        relevant_ids=relevant_ids,
        k=5,
    )

    assert result == 0.6


def test_recall_at_k_with_no_relevant_chunks():
    result = recall_at_k(
        retrieved_ids=["chunk_1", "chunk_2"],
        relevant_ids=set(),
        k=2,
    )

    assert result == 0.0
    
    


 
def test_mean_reciprocal_rank():
    retrieved_ids = [
        "chunk_1",
        "chunk_2",
        "chunk_3",
        "chunk_4",
        "chunk_5",
    ]

    relevant_ids = {"chunk_3", "chunk_4"}

    result = mean_reciprocal_rank(
        retrieved_ids=retrieved_ids,
        relevant_ids=relevant_ids,
    )

    assert result == 1 / 3


def test_mean_reciprocal_rank_with_first_result_relevant():
    result = mean_reciprocal_rank(
        retrieved_ids=["chunk_1", "chunk_2"],
        relevant_ids={"chunk_1"},
    )

    assert result == 1.0


def test_mean_reciprocal_rank_with_no_relevant_results():
    result = mean_reciprocal_rank(
        retrieved_ids=["chunk_1", "chunk_2"],
        relevant_ids={"chunk_5"},
    )

    assert result == 0.0
    
    
    
    
    
def test_ndcg_at_k_perfect_ranking():
    retrieved_ids = ["chunk_1", "chunk_2", "chunk_3"]

    relevance_scores = {
        "chunk_1": 3,
        "chunk_2": 2,
        "chunk_3": 1,
    }

    result = ndcg_at_k(
        retrieved_ids=retrieved_ids,
        relevance_scores=relevance_scores,
        k=3,
    )

    assert result == 1.0


def test_ndcg_at_k_incorrect_ranking():
    retrieved_ids = ["chunk_3", "chunk_2", "chunk_1"]

    relevance_scores = {
        "chunk_1": 3,
        "chunk_2": 2,
        "chunk_3": 1,
    }

    result = ndcg_at_k(
        retrieved_ids=retrieved_ids,
        relevance_scores=relevance_scores,
        k=3,
    )

    assert 0 < result < 1


def test_ndcg_at_k_with_no_relevant_chunks():
    result = ndcg_at_k(
        retrieved_ids=["chunk_1", "chunk_2"],
        relevance_scores={
            "chunk_1": 0,
            "chunk_2": 0,
        },
        k=2,
    )

    assert result == 0.0