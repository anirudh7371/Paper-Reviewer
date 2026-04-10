"""Pydantic models for API request/response schemas."""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class ProcessingStatus(str, Enum):
    """Paper processing status."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class PaperUploadResponse(BaseModel):
    """Response model for paper upload."""

    paper_id: str
    filename: str
    status: ProcessingStatus
    message: str = "Paper upload initiated"


class PaperMetadata(BaseModel):
    """Paper metadata model."""

    paper_id: str
    filename: str
    title: Optional[str] = None
    authors: Optional[List[str]] = None
    upload_date: datetime
    status: ProcessingStatus
    chunk_count: Optional[int] = None
    s3_key: Optional[str] = None


class SearchRequest(BaseModel):
    """Request model for semantic search."""

    query: str = Field(..., description="Search query text")
    paper_ids: Optional[List[str]] = Field(
        None, description="Filter search to specific papers (optional)"
    )
    top_k: int = Field(5, ge=1, le=20, description="Number of results to return")


class SearchResult(BaseModel):
    """Individual search result."""

    paper_id: str
    chunk_text: str
    section: Optional[str] = None
    page_num: Optional[int] = None
    relevance_score: float


class SearchResponse(BaseModel):
    """Response model for semantic search."""

    query: str
    results: List[SearchResult]
    total_results: int


class QARequest(BaseModel):
    """Request model for question answering."""

    question: str = Field(..., description="Question to ask about the papers")
    paper_ids: Optional[List[str]] = Field(
        None, description="Limit search to specific papers (optional)"
    )


class QAResponse(BaseModel):
    """Response model for question answering."""

    question: str
    answer: str
    sources: List[SearchResult]


class SummaryRequest(BaseModel):
    """Request model for paper summary."""

    summary_type: str = Field(
        "full", description="Type of summary: 'full' or 'abstract'"
    )


class SummaryResponse(BaseModel):
    """Response model for paper summary."""

    paper_id: str
    summary_type: str
    summary: str


class ComparisonRequest(BaseModel):
    """Request model for multi-paper comparison."""

    paper_ids: List[str] = Field(..., min_items=2, description="Papers to compare")
    aspect: str = Field(
        "overall",
        description="Comparison aspect: 'methodology', 'findings', 'limitations', or 'overall'",
    )


class ComparisonResponse(BaseModel):
    """Response model for paper comparison."""

    paper_ids: List[str]
    aspect: str
    comparison: str
    sources: List[SearchResult]


class ReviewResponse(BaseModel):
    """Response model for review generation."""

    paper_id: str
    review: str
    sections: dict = Field(
        description="Structured review sections: summary, strengths, weaknesses, etc."
    )
