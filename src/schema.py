"""Data models for SEBI Reference Extraction Agent"""

from pydantic import BaseModel, Field, field_validator
from typing import List, Literal, Optional
from datetime import datetime


class Reference(BaseModel):
    """A single reference extracted from a circular"""

    reference_id: str = Field(default="", description="Unique ID for this reference (assigned post-extraction)")
    reference_type: Literal[
        "circular", "regulation", "act", "section", "master_circular", "other"
    ] = Field(..., description="Type of reference")
    title: str = Field(..., description="Full title or identifier of referenced document")
    page_number: int = Field(..., gt=0, description="Page number where reference appears")
    context: str = Field(..., description="Surrounding text snippet")
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Confidence score 0-1"
    )
    extracted_text: str = Field(..., description="Raw text that was extracted")

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Title cannot be empty")
        return v.strip()


class ExtractionResult(BaseModel):
    """Direct output from PydanticAI extraction agent."""

    references: List[Reference]


class CircularMetadata(BaseModel):
    """Metadata about the processed circular"""

    filename: str
    processing_date: datetime
    model_used: str
    processing_time_seconds: float = Field(..., ge=0)
    estimated_cost_usd: float = Field(..., ge=0)
    total_pages: int = Field(..., gt=0)


class Statistics(BaseModel):
    """Statistics about extracted references"""

    total_references: int = Field(..., ge=0)
    references_by_type: dict[str, int]
    average_confidence: float = Field(..., ge=0, le=1)
    pages_with_references: List[int]


class AgentOutput(BaseModel):
    """Complete output from the agent"""

    circular_metadata: CircularMetadata
    references: List[Reference]
    statistics: Statistics

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}
