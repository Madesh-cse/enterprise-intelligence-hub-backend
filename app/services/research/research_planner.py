from typing import Literal
from openai import OpenAI
from pydantic import BaseModel, Field
from app.core.config import settings


openai_client = OpenAI( api_key=settings.OPENAI_API_KEY)

class ResearchTask(BaseModel):
    task_id: int = Field(description="Unique sequential task number")
    title: str = Field(
        min_length=3,
        max_length=150,
        description="Short title describing the research task"
    )
    description: str = Field(  min_length=10,  description="What this research task should investigate")
    research_type: Literal[
        "internal",
        "web",
        "both"
    ] = Field(
        description=(
            "Whether the task requires internal documents, "
            "external web research, or both"
        )
    )

    priority: Literal[  "high",  "medium",  "low"] = Field(
        description="Priority of the research task"
    )


class ResearchPlan(BaseModel):
    original_question: str
    research_objective: str = Field(description="Main objective of the research" )
    tasks: list[ResearchTask] = Field(
        min_length=2,
        max_length=8,
        description="Ordered research tasks"
    )
    expected_output: str = Field(  description="Description of the expected final research report")


RESEARCH_PLANNER_PROMPT = """
You are the Research Planning Agent of Enterprise Intelligence Hub (EIH).

Your responsibility is to convert complex user research questions
into clear, actionable research tasks.

RULES:

1. Understand the user's original research objective.
2. Break complex questions into 2 to 8 focused research tasks.
3. Avoid duplicate or overlapping tasks.
4. Keep each task specific and actionable.
5. Assign the appropriate research type:
   - internal: Information should come from company knowledge bases.
   - web: Information should come from external web research.
   - both: Both internal and external evidence are useful.
6. Assign priority based on importance to the user's objective.
7. Preserve the original intent of the question.
8. Do not answer the research question.
9. Do not invent findings or evidence.
10. Make tasks logically ordered.

Return a structured research plan.
"""


def create_research_plan( question: str,) -> ResearchPlan:
    question = question.strip()
    if len(question) < 10:
        raise ValueError( "Research question must contain at least 10 characters.")

    if len(question) > 2000:
        raise ValueError( "Research question cannot exceed 2000 characters." )

    response = openai_client.responses.parse(
        model=settings.OPENAI_MODEL,
        input=[
            {
                "role": "system",
                "content": RESEARCH_PLANNER_PROMPT,
            },
            {
                "role": "user",
                "content": question,
            },
        ],
        text_format=ResearchPlan,
    )

    research_plan = response.output_parsed
    if research_plan is None:
        raise ValueError(  "Unable to generate a valid research plan." )
    return research_plan
