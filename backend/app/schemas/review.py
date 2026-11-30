from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ReviewHistoryOut(BaseModel):
    """Schema for an audit entry of human review field modifications."""
    id: str
    field_name: str
    original_value: Optional[str] = None
    corrected_value: Optional[str] = None
    reviewer_id: str
    timestamp: datetime

    model_config = {"from_attributes": True}


class ReviewTaskOut(BaseModel):
    """Schema representing a pending or resolved human review task."""
    id: str
    document_id: str
    extraction_run_id: str
    review_status: str
    priority: str
    assigned_to: Optional[str] = None
    review_notes: Optional[str] = None
    opened_at: datetime
    resolved_at: Optional[datetime] = None
    
    # Nested document metadata
    document_filename: Optional[str] = None
    predicted_type: Optional[str] = None
    overall_confidence: float = 0.0
    structured_json: Dict[str, Any] = Field(default_factory=dict)
    history: List[ReviewHistoryOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class FieldCorrectionItem(BaseModel):
    """A single field modification payload."""
    field_name: str = Field(..., description="Name of the field being corrected")
    corrected_value: Any = Field(..., description="New verified value")


class SubmitCorrectionPayload(BaseModel):
    """Batch modification request submitted by reviewer."""
    corrections: List[FieldCorrectionItem]
    reviewer_id: str = "human_reviewer"
    notes: Optional[str] = None
