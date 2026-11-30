from pathlib import Path
from typing import List

from backend.app.models.base_extractor import (
    BaseDocumentExtractor,
    ExtractionResult,
)
from backend.app.models.mock_extractor import MockDocumentExtractor
from backend.app.ocr.base_ocr import OCRResult
from backend.app.utils.logging import logger


class LayoutLMv3Extractor(BaseDocumentExtractor):
    """
    Document Understanding Model Adapter for LayoutLMv3.
    Operates on token-level OCR text and 0-1000 normalized spatial coordinates.
    """

    def __init__(self, model_name: str = "microsoft/layoutlmv3-base"):
        self.model_name = model_name
        self._fallback_extractor = MockDocumentExtractor()
        self._is_loaded = False
        logger.info(f"Initialized LayoutLMv3 adapter interface for {model_name}.")

    def extract(
        self,
        document_id: str,
        document_type: str,
        page_image_paths: List[Path],
        ocr_results: List[OCRResult],
    ) -> ExtractionResult:
        logger.debug("Executing LayoutLMv3 extraction (fallback interface).")
        res = self._fallback_extractor.extract(
            document_id, document_type, page_image_paths, ocr_results
        )
        res.model_backend = "layoutlmv3 (interface_mode)"
        return res
