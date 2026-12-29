from tavily import TavilyClient
from app.core.config import settings
from app.services.research.research_planner import ResearchTask


def research_web_task( task: ResearchTask, max_results: int = 5,) -> dict:
    """
    Search external websites for evidence
    related to an individual research task.
    """
    if task.research_type not in ("web", "both"):
        raise ValueError( "This research task does not require web research." )

    if max_results < 1 or max_results > 10:
        raise ValueError(   "max_results must be between 1 and 10.")

    if not settings.TAVILY_API_KEY:
        raise ValueError(  "Tavily API key is not configured.")

    # Create a focused search query.
    search_query = ( f"{task.title}. {task.description}" )
    tavily_client = TavilyClient( api_key=settings.TAVILY_API_KEY )
    # Perform external web search.
    response = tavily_client.search(
        query=search_query,
        search_depth="advanced",
        max_results=max_results,
        topic="general",
        include_answer=False,
        include_raw_content=False,
    )

    results = response.get("results", [])
    evidence = []
    for index, result in enumerate(results, start=1):
        content = result.get("content", "").strip()
        url = result.get("url")
        # Ignore incomplete search results.
        if not content or not url:
            continue
        evidence.append(
            {
                "evidence_id": index,
                "source_label": f"External Source {index}",
                "title": result.get("title", "Untitled"),
                "url": url,
                "content": content,
                "relevance_score": result.get("score"),
                "source_type": "web",
            }
        )
    return {
        "task_id": task.task_id,
        "task_title": task.title,
        "research_type": "web",
        "total_evidence": len(evidence),
        "evidence": evidence,
    }
