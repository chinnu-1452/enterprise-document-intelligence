from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str = "healthy"
    version: str
    environment: str
    database_connected: bool
    supported_document_types: List[str]
    active_model_backend: str
    timestamp: datetime


class DocumentPageOut(BaseModel):
    """Page metadata output schema."""
    id: str
    page_number: int
    width: int
    height: int
    raw_image_path: Optional[str] = None
    processed_image_path: Optional[str] = None

    model_config = {"from_attributes": True}


class DocumentOut(BaseModel):
    """Document output schema."""
    id: str
    original_filename: str
    file_type: str
    file_size_bytes: int
    predicted_type: str
    classification_confidence: float
    processing_status: str
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    pages: List[DocumentPageOut] = []

    model_config = {"from_attributes": True}


class DocumentUploadResponse(BaseModel):
    """Response returned upon successful document upload."""
    message: str
    document: DocumentOut


class APIErrorResponse(BaseModel):
    """Standardized API error response format."""
    detail: str
    error_code: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
