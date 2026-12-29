from typing import Any
from uuid import UUID

from app.services.research.research_planner import ( create_research_plan,)
from app.services.research.internal_research_service import ( research_internal_task,)
from app.services.research.web_research_service import ( research_web_task,)
from app.services.research.evidence_service import (collect_evidence,)
from app.services.research.evidence_evaluation_service import (  evaluate_evidence,)
from app.services.research.research_synthesis_service import ( synthesize_research,)


def orchestrate_research( question: str, organization_id: UUID, knowledge_base_id: UUID, internal_top_k: int = 5, web_max_results: int = 5,relevance_threshold: int = 50,) -> dict[str, Any]:
    if not question or not question.strip():
        raise ValueError("Research question cannot be empty.")

    if internal_top_k < 1:
        raise ValueError("internal_top_k must be greater than zero.")

    if not 1 <= web_max_results <= 10:
        raise ValueError("web_max_results must be between 1 and 10.")

    if not 0 <= relevance_threshold <= 100:
        raise ValueError( "relevance_threshold must be between 0 and 100.")

    #Generate Research Plan
    research_plan = create_research_plan(question)
    task_results = []
    all_relevant_evidence = []
    total_collected_evidence = 0
    total_relevant_evidence = 0
    total_irrelevant_evidence = 0

    for task in research_plan.tasks:
        internal_results = {}
        web_results = {}
        # Internal research
        if task.research_type in ("internal", "both"):
            internal_results = research_internal_task(
                task=task,
                organization_id=organization_id,
                knowledge_base_id=knowledge_base_id,
                top_k=internal_top_k,
            )

        # External web research
        if task.research_type in ("web", "both"):
            web_results = research_web_task(
                task=task,
                max_results=web_max_results,
            )

        collected = collect_evidence(  internal_results=internal_results,web_results=web_results,)
        total_collected_evidence += collected["total_evidence"]
        # Evaluate Evidence
        evaluation = evaluate_evidence(
            task_title=task.title,
            task_description=task.description,
            evidence=collected["evidence"],
            relevance_threshold=relevance_threshold,
        )

        total_relevant_evidence += ( evaluation["relevant_evidence_count"])
        total_irrelevant_evidence += ( evaluation["irrelevant_evidence_count"])
        #Evidence with Global Unique IDs
        task_relevant_evidence = []
        for item in evaluation["relevant_evidence"]:
            global_evidence_id = (f"T{task.task_id}_{item['evidence_id']}" )
            updated_item = {
                **item,
                "evidence_id": global_evidence_id,
                "task_id": task.task_id,
                "task_title": task.title,
            }

            task_relevant_evidence.append(updated_item)
            all_relevant_evidence.append(updated_item)
            
        # Store Task Result
        task_results.append({
            "task_id": task.task_id,
            "task_title": task.title,
            "research_type": task.research_type,
            "collected_evidence_count": collected["total_evidence"],
            "relevant_evidence_count": (
                evaluation["relevant_evidence_count"]
            ),
            "irrelevant_evidence_count": (
                evaluation["irrelevant_evidence_count"]
            ),
            "relevant_evidence": task_relevant_evidence,
        })

    #  Generate Final Research Synthesis

    final_synthesis = synthesize_research(
        task_title=research_plan.research_objective,
        task_description=(
            f"Original question: {question}\n"
            f"Expected output: {research_plan.expected_output}"
        ),
        relevant_evidence=all_relevant_evidence,
    )
    
    # Reesearch Result
    return {
        "original_question": question,
        "research_objective": research_plan.research_objective,
        "expected_output": research_plan.expected_output,
        "research_plan": [
            task.model_dump()
            for task in research_plan.tasks
        ],
        "execution_summary": {
            "total_tasks": len(research_plan.tasks),
            "total_collected_evidence": total_collected_evidence,
            "total_relevant_evidence": total_relevant_evidence,
            "total_irrelevant_evidence": total_irrelevant_evidence,
            "total_synthesis_sources": final_synthesis["total_sources"],
        },

        "task_results": task_results,
        "final_report": final_synthesis,
    }
