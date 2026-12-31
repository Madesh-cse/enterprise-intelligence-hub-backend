# precision is define Total Relevent chunks / Total Retrieved Chunks

def precision_at_k(  retrieved_ids: list[str], relevant_ids: set[str], k: int,) -> float:
    """
    Calculate Precision@K.
    Precision@K = Relevant retrieved items / K
    """
    if k < 1:
        raise ValueError("k must be greater than zero.")

    if not retrieved_ids or not relevant_ids:
        return 0.0
    retrieved_at_k = retrieved_ids[:k]
    if not retrieved_at_k:
        return 0.0
    relevant_retrieved = sum(
        1
        for chunk_id in retrieved_at_k
        if chunk_id in relevant_ids
    )

    return relevant_retrieved / len(retrieved_at_k)



# recall is defined as Total relevent chunks / retrived relevent chunks
def recall_at_k( retrieved_ids: list[str],relevant_ids: set[str], k: int,) -> float:
    """
    Calculate Recall@K.
    Recall@K = Relevant retrieved items / Total relevant items
    """
    if k < 1:
        raise ValueError("k must be greater than zero.")

    if not relevant_ids:
        return 0.0
    retrieved_at_k = retrieved_ids[:k]
    relevant_retrieved = sum(
        1
        for chunk_id in retrieved_at_k
        if chunk_id in relevant_ids
    )
    return relevant_retrieved / len(relevant_ids)



def mean_reciprocal_rank(  retrieved_ids: list[str],   relevant_ids: set[str],   k: int | None = None,) -> float:
    """
    Calculate Reciprocal Rank for a single query.
    MRR = 1 / Rank of the first relevant result.
    Note:
        For a single query, this returns Reciprocal Rank.
        For multiple queries, average these values to obtain MRR.
    """
    if k is not None and k < 1:
        raise ValueError("k must be greater than zero.")
    if not relevant_ids:
        return 0.0
    retrieved_at_k = retrieved_ids if k is None else retrieved_ids[:k]
    for rank, chunk_id in enumerate(retrieved_at_k, start=1):
        if chunk_id in relevant_ids:
            return 1.0 / rank
    return 0.0


# Based on the ranking position it said how relevent the chunk it related to questions

import math


def ndcg_at_k( retrieved_ids: list[str],  relevance_scores: dict[str, int],   k: int,) -> float:
    """
    Calculate Normalized Discounted Cumulative Gain at K.

    Relevance scores:
        0 = Not relevant
        1 = Partially relevant
        2 = Relevant
        3 = Highly relevant
    """

    if k < 1:
        raise ValueError("k must be greater than zero.")
    if any(
        not isinstance(score, int)
        or isinstance(score, bool)
        or score < 0
        for score in relevance_scores.values()
    ):
        raise ValueError("Relevance scores must be non-negative integers.")

    if not retrieved_ids or not relevance_scores:
        return 0.0

    retrieved_at_k = retrieved_ids[:k]
    def calculate_dcg(scores: list[int]) -> float:
        return sum(
            score / math.log2(position + 2)
            for position, score in enumerate(scores)
        )

    # Calculate DCG using actual retrieval order.
    actual_scores = [
        relevance_scores.get(chunk_id, 0)
        for chunk_id in retrieved_at_k
    ]

    dcg = calculate_dcg(actual_scores)

    # Calculate ideal DCG using descending relevance.
    ideal_scores = sorted(
        relevance_scores.values(),
        reverse=True,
    )[:k]

    idcg = calculate_dcg(ideal_scores)

    if idcg == 0:
        return 0.0

    return dcg / idcg
