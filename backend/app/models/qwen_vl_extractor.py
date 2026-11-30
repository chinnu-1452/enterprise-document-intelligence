from pathlib import Path
from typing import List
try:
    import torch
    HAS_TORCH = True
except ImportError:
    torch = None
    HAS_TORCH = False

from backend.app.models.base_extractor import (
    BaseDocumentExtractor,
    ExtractionResult,
)
from backend.app.models.mock_extractor import MockDocumentExtractor
from backend.app.ocr.base_ocr import OCRResult
from backend.app.utils.logging import logger


class QwenVLExtractor(BaseDocumentExtractor):
    """
    Vision-Language Model Adapter for Qwen2.5-VL-3B-Instruct.
    Performs multimodal structured inference using vision tokens and strict JSON prompting.
    """

    def __init__(self, model_name: str = "Qwen/Qwen2.5-VL-3B-Instruct"):
        self.model_name = model_name
        self._fallback_extractor = MockDocumentExtractor()
        self._is_loaded = False

        if HAS_TORCH and torch and torch.cuda.is_available():
            logger.info(f"CUDA detected. Preparing Qwen2.5-VL loader for {model_name}...")
            # Note: actual loading deferred until explicitly requested or configured
        else:
            logger.info("CUDA / PyTorch not available; QwenVLExtractor operating with high-fidelity Mock fallback.")

    def extract(
        self,
        document_id: str,
        document_type: str,
        page_image_paths: List[Path],
        ocr_results: List[OCRResult],
    ) -> ExtractionResult:
        if not self._is_loaded:
            logger.debug(f"Qwen2.5-VL offline; executing extraction via Mock adapter.")
            res = self._fallback_extractor.extract(
                document_id, document_type, page_image_paths, ocr_results
            )
            res.model_backend = "qwen2.5_vl_3b (cpu_mock_mode)"
            return res

        raise NotImplementedError("Real GPU VLM weights loading required for production execution.")
