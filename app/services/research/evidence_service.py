from typing import Any
from urllib.parse import urlsplit, urlunsplit

def _normalize_url(url: str) -> str:
    """Normalize URLs for duplicate detection."""
    parsed = urlsplit(url.strip())
    return urlunsplit(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path.rstrip("/"),
            parsed.query,
            "",
        )
    )


def collect_evidence(  internal_results: dict | None = None,  web_results: dict | None = None,) -> dict:
    """
    Combine internal and external research results
    into one standardized evidence collection.
    """
    internal_results = internal_results or {}
    web_results = web_results or {}
    evidence_collection: list[dict[str, Any]] = []
    seen_internal_chunks: set[str] = set()
    seen_web_urls: set[str] = set()
    # Collect the necessary evidence both internal and external
    def add_evidence(item: dict, source_type: str) -> None:
        content = (item.get("content") or "").strip()
        if not content:
            return
        if source_type == "internal":
            chunk_id = item.get("chunk_id")
            if not chunk_id:
                return

            if chunk_id in seen_internal_chunks:
                return
            seen_internal_chunks.add(chunk_id)
            document_id = item.get("document_id")
            if not document_id:
                return
            evidence = {
                "evidence_id": None,
                "source_type": "internal",
                "source_label": item.get("source_label"),
                "title": None,
                "document_id": str(document_id),
                "chunk_id": str(chunk_id),
                "chunk_index": item.get("chunk_index"),
                "url": None,
                "content": content,
                "relevance_score": None,
                "retrieval_distance": item.get("distance"),
            }
        else:
            url = item.get("url")
            if not url:
                return
            normalized_url = _normalize_url(url)
            if normalized_url in seen_web_urls:
                return
            seen_web_urls.add(normalized_url)
            evidence = {
                "evidence_id": None,
                "source_type": "web",
                "source_label": item.get("source_label"),
                "title": item.get("title"),
                "document_id": None,
                "chunk_id": None,
                "chunk_index": None,
                "url": url,
                "content": content,
                "relevance_score": item.get("relevance_score"),
                "retrieval_distance": None,
            }

        evidence_collection.append(evidence)

    # Collect internal evidence. and external evidence
    for item in internal_results.get("evidence", []):
        add_evidence(item, "internal")

    for item in web_results.get("evidence", []):
        add_evidence(item, "web")

    # Assign unified evidence IDs.
    for index, evidence in enumerate(
        evidence_collection,
        start=1,
    ):
        evidence["evidence_id"] = f"E{index}"

    return {
        "task_id": internal_results.get( "task_id", web_results.get("task_id"), ),
        "task_title": internal_results.get("task_title", web_results.get("task_title"),),
        "total_evidence": len(evidence_collection),
        "internal_evidence_count": sum(
            item["source_type"] == "internal"
            for item in evidence_collection
        ),
        "web_evidence_count": sum(
            item["source_type"] == "web"
            for item in evidence_collection
        ),
        "evidence": evidence_collection,
    }
