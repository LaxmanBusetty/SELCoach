"""Pydantic schemas for API requests and responses."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class ChatRequest(BaseModel):
    """Request schema for chat endpoint."""
    query: str = Field(..., description="User query for lesson plan generation")
    context: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional context: grade_band, casel (list), duration_minutes"
    )


class Citation(BaseModel):
    """Citation metadata."""
    source_id: str
    source_title: Optional[str] = None
    publisher: Optional[str] = None
    published_at: Optional[datetime] = None
    snippet: Optional[str] = None


class SafetyInfo(BaseModel):
    """Safety validation result."""
    label: str = Field(..., description="safe | needs_review | reject")
    notes: Optional[str] = None


class AnswerContent(BaseModel):
    """Structured answer content."""
    format: str = Field(default="lesson_plan", description="Response format")
    content: str = Field(..., description="Full lesson plan text")
    disclaimer: str = Field(
        default="This is not medical or diagnostic advice.",
        description="Safety disclaimer"
    )


class ChatResponse(BaseModel):
    """Response schema for chat endpoint."""
    role_routed: str = Field(default="teacher", description="Role identifier")
    safety: SafetyInfo
    answer: AnswerContent
    citations: List[Citation] = Field(default_factory=list)
    why_this_answer: str = Field(..., description="Brief rationale for the response")


class IngestRequest(BaseModel):
    """Request schema for admin ingest endpoint."""
    path: str = Field(..., description="Path to data directory")
    default_grade: Optional[str] = Field(default=None, description="Default grade band")
    default_casel: Optional[List[str]] = Field(default=None, description="Default CASEL competencies")


class IngestResponse(BaseModel):
    """Response schema for admin ingest endpoint."""
    status: str
    documents_processed: int
    chunks_created: int
    message: str

