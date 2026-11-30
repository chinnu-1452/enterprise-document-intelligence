from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class OCRToken(BaseModel):
    """Spatial bounding box and confidence for an individual extracted token or word."""
    text: str
    bbox: List[int] = Field(..., description="[x0, y0, x1, y1] coordinates")
    confidence: float = Field(1.0, ge=0.0, le=1.0)


class OCRResult(BaseModel):
    """Consolidated OCR extraction result for a document page."""
    raw_text: str
    tokens: List[OCRToken] = Field(default_factory=list)
    average_confidence: float = 1.0
    engine: str = "base"

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary for JSON persistence."""
        return {
            "raw_text": self.raw_text,
            "tokens": [t.model_dump() for t in self.tokens],
            "average_confidence": round(self.average_confidence, 4),
            "engine": self.engine,
        }


class BaseOCREngine(ABC):
    """Abstract interface for Optical Character Recognition engines."""

    @abstractmethod
    def extract_from_image(self, image_path: Path) -> OCRResult:
        """Extract text and bounding boxes from an image file."""
        pass

    @abstractmethod
    def extract_from_pdf_page(self, pdf_path: Path, page_number: int) -> OCRResult:
        """Extract text and bounding boxes from a native PDF page."""
        pass
