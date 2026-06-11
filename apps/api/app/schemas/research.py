from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


ResearchDepth = Literal["quick", "standard", "deep"]
ResearchStatus = Literal["running", "completed", "failed"]
ReadStatus = Literal["success", "failed"]


class ResearchRunCreate(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    depth: ResearchDepth = "standard"


class ResearchRunCreateResponse(BaseModel):
    run_id: str
    status: ResearchStatus
    report_markdown: str


class ResearchPlan(BaseModel):
    research_question: str
    objectives: list[str]
    sub_questions: list[str]
    search_queries: list[str]
    expected_output_structure: list[str]


class SearchResult(BaseModel):
    id: str
    title: str
    url: str
    snippet: str
    source_type: str
    score: float
    query: str | None = None


class SourceDocument(BaseModel):
    source_id: str
    title: str
    url: str
    author: str | None = None
    published_at: str | None = None
    content_text: str = ""
    retrieved_at: str
    read_status: ReadStatus = "success"
    error: str | None = None


class SourceNote(BaseModel):
    source_id: str
    summary: str
    key_points: list[str]
    claims: list[str]
    evidence_snippets: list[str]
    limitations: list[str]
    relevance_score: float


class ResearchRunListItem(BaseModel):
    id: str
    question: str
    depth: ResearchDepth
    status: ResearchStatus
    created_at: datetime
    updated_at: datetime


class ResearchRunDetail(ResearchRunListItem):
    plan: ResearchPlan | dict
    search_results: list[SearchResult]
    sources: list[SourceDocument]
    notes: list[SourceNote]
    final_report_markdown: str
    errors: list[str]
