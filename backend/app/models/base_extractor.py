from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from backend.app.ocr.base_ocr import OCRResult


class FieldEvidence(BaseModel):
    """Spatial and textual evidence supporting an extracted field."""
    field_name: str
    field_path: str
    predicted_value: Any
    confidence: float = 1.0
    page_number: int = 1
    bounding_box: Optional[List[int]] = None  # [x0, y0, x1, y1]
    is_validated: bool = True
    requires_review: bool = False


class ExtractionResult(BaseModel):
    """Normalized structured extraction payload produced by a document model."""
    document_type: str
    extracted_data: Dict[str, Any]
    field_evidences: List[FieldEvidence] = Field(default_factory=list)
    raw_model_response: str = ""
    model_backend: str
    model_version: str = "1.0"
    latency_seconds: float = 0.0
    estimated_cost_usd: float = 0.0
    validation_status: str = "valid"
    validation_errors: List[str] = Field(default_factory=list)


class BaseDocumentExtractor(ABC):
    """Abstract interface defining document information extraction backends."""

    @abstractmethod
    def extract(
        self,
        document_id: str,
        document_type: str,
        page_image_paths: List[Path],
        ocr_results: List[OCRResult],
    ) -> ExtractionResult:
        """Extract structured fields conforming to the schema of document_type."""
        pass
