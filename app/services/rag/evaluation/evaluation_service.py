import json
from uuid import UUID
from openai import OpenAI
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.document_chunk import DocumentChunk
from app.models.evaluation_case import EvaluationCase
from app.models.evaluation_dataset import EvaluationDataset
from app.services.rag.evaluation.retrieval_metrics import (precision_at_k, recall_at_k, mean_reciprocal_rank, ndcg_at_k,)
from app.services.rag.semantic_search_service import semantic_search

evaluation_client = OpenAI(api_key=settings.OPENAI_API_KEY)

RELEVANCE_THRESHOLD = 2
AI_BATCH_SIZE = 20


def _assess_chunk_relevance( question: str,chunks: list[DocumentChunk],) -> dict[str, int]:
    """
    Assess relevance of document chunks against a question.

    Scores:
        0 = Not relevant
        1 = Partially relevant
        2 = Relevant
        3 = Highly relevant
    """

    if not chunks:
        return {}
    relevance_scores: dict[str, int] = {}
    # Evaluate chunks in batches to avoid oversized requests.
    for start in range(0, len(chunks), AI_BATCH_SIZE):
        batch = chunks[start:start + AI_BATCH_SIZE]
        chunk_payload = [
            {
                "chunk_id": str(chunk.id),
                "content": chunk.content[:5000],
            }
            for chunk in batch
        ]

        prompt = f"""
You are an expert enterprise document relevance evaluator.

Evaluate how relevant each document chunk is to the question.

QUESTION:
{question}

DOCUMENT CHUNKS:
{json.dumps(chunk_payload, ensure_ascii=False)}

Use these relevance scores:

0 = Not relevant
1 = Partially relevant
2 = Relevant
3 = Highly relevant

Evaluate each chunk independently.

Return only valid JSON in this format:

{{
    "scores": [
        {{
            "chunk_id": "exact chunk UUID",
            "score": 0
        }}
    ]
}}

Return exactly one score for every supplied chunk.
Do not invent chunk IDs.
"""

        response = evaluation_client.chat.completions.create(
            model="gpt-5.6-luna",
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            response_format={"type": "json_object"},
        )

        result = json.loads(response.choices[0].message.content or "{}")
        batch_ids = {str(chunk.id) for chunk in batch}
        batch_scores = {}
        for item in result.get("scores", []):
            chunk_id = item.get("chunk_id")
            score = item.get("score")

            if (
                chunk_id not in batch_ids
                or isinstance(score, bool)
                or not isinstance(score, int)
                or score not in (0, 1, 2, 3)
                or chunk_id in batch_scores
            ):
                raise ValueError("AI relevance evaluator returned invalid chunk scores." )
            batch_scores[chunk_id] = score
        if set(batch_scores) != batch_ids:
            raise ValueError(  "AI relevance evaluator did not score every chunk."  )

        relevance_scores.update(batch_scores)

    return relevance_scores


def _calculate_metrics(  retrieved_ids: list[str], relevance_scores: dict[str, int], k: int,) -> dict:
    relevant_ids = {
        chunk_id
        for chunk_id, score in relevance_scores.items()
        if score >= RELEVANCE_THRESHOLD
    }

    return {
        "precision_at_k": precision_at_k(  retrieved_ids,  relevant_ids,  k,),
        "recall_at_k": recall_at_k( retrieved_ids,  relevant_ids,  k, ),
        "mrr": mean_reciprocal_rank( retrieved_ids,   relevant_ids, k,),
        "ndcg_at_k": ndcg_at_k( retrieved_ids, relevance_scores,  k, ),
    }


def evaluate_retrieval(db: Session,organization_id: UUID, knowledge_base_id: UUID, document_id: UUID, dataset_id: UUID, k: int = 5,) -> dict:
    if k < 1:
        raise ValueError("k must be greater than zero.")
    dataset = (
        db.query(EvaluationDataset)
        .filter(
            EvaluationDataset.id == dataset_id,
            EvaluationDataset.organization_id == organization_id,
            EvaluationDataset.knowledge_base_id == knowledge_base_id,
            EvaluationDataset.document_id == document_id,
            EvaluationDataset.status == "ACTIVE",
        )
        .first()
    )

    if not dataset:
        raise ValueError("Evaluation dataset not found.")

    cases = (
        db.query(EvaluationCase)
        .filter(EvaluationCase.dataset_id == dataset.id)
        .order_by(EvaluationCase.created_at.asc())
        .all()
    )

    if not cases:
        raise ValueError("Evaluation dataset contains no questions.")
    case_results = []
    for case in cases:
        retrieved_documents = semantic_search(
            query=case.query,
            organization_id=organization_id,
            knowledge_base_id=knowledge_base_id,
            document_id=document_id,
            top_k=k,
        )
        retrieved_ids = [
            str(item["chunk_id"])
            for item in retrieved_documents
        ]

        relevance_scores = {
            str(chunk_id): int(score)
            for chunk_id, score in (case.relevance_scores or {}).items()
        }

        # Preserve compatibility with existing manually labelled datasets.
        metrics = _calculate_metrics(  retrieved_ids,  relevance_scores,  k, )
        case_results.append({
            "case_id": str(case.id),
            "metrics": metrics,
        })
    metric_names = ("precision_at_k","recall_at_k","mrr","ndcg_at_k",)
    total_cases = len(case_results)
    average_metrics = {
        name: sum(
            result["metrics"][name]
            for result in case_results
        ) / total_cases
        for name in metric_names
    }

    return {
        "dataset_id": str(dataset.id),
        "document_id": str(document_id),
        "total_queries": total_cases,
        "k": k,
        "metrics": average_metrics,
        "results": case_results,
    }


def evaluate_single_question(  db: Session,  organization_id: UUID,  knowledge_base_id: UUID, document_id: UUID,  question: str,   k: int = 5,) -> dict:
    if not question or not question.strip():
        raise ValueError("Evaluation question cannot be empty.")
    if k < 1:
        raise ValueError("k must be greater than zero.")
    # Load the complete document chunk corpus within the authorized scope.
    all_chunks = (
        db.query(DocumentChunk)
        .filter(
            DocumentChunk.organization_id == organization_id,
            DocumentChunk.document_id == document_id,
        )
        .order_by(DocumentChunk.chunk_index.asc())
        .all()
    )
    if not all_chunks:
        return {
            "question": question.strip(),
            "document_id": str(document_id),
            "total_corpus_chunks": 0,
            "total_relevant_chunks": 0,
            "retrieved_chunks": 0,
            "k": k,
            "metrics": {
                "precision_at_k": 0.0,
                "recall_at_k": 0.0,
                "mrr": 0.0,
                "ndcg_at_k": 0.0,
            },
            "evaluation_method": "AI-based relevance assessment",
        }

    # Assess relevance across the complete document corpus.
    relevance_scores = _assess_chunk_relevance(  question.strip(),  all_chunks, )
    # Retrieve the actual top-K passages using the existing RAG retriever.
    retrieved_documents = semantic_search(
        query=question.strip(),
        organization_id=organization_id,
        knowledge_base_id=knowledge_base_id,
        document_id=document_id,
        top_k=k,
    )

    retrieved_ids = [
        str(item["chunk_id"])
        for item in retrieved_documents
    ]

    metrics = _calculate_metrics(  retrieved_ids,  relevance_scores,  k,)

    total_relevant = sum(
        1
        for score in relevance_scores.values()
        if score >= RELEVANCE_THRESHOLD
    )

    return {
        "question": question.strip(),
        "document_id": str(document_id),
        "total_corpus_chunks": len(all_chunks),
        "total_relevant_chunks": total_relevant,
        "retrieved_chunks": len(retrieved_ids),
        "k": k,
        "metrics": metrics,
        "evaluation_method": "AI-based relevance assessment",
        "relevance_threshold": RELEVANCE_THRESHOLD,
    }
