from backend.app.config import settings
from backend.app.models.base_extractor import BaseDocumentExtractor
from backend.app.models.mock_extractor import MockDocumentExtractor
from backend.app.models.qwen_vl_extractor import QwenVLExtractor
from backend.app.models.layoutlm_extractor import LayoutLMv3Extractor


def get_document_extractor(backend_name: str = None) -> BaseDocumentExtractor:
    """Return configured model extractor backend."""
    selected = backend_name or settings.DEFAULT_MODEL_BACKEND
    if selected == "qwen_vl":
        return QwenVLExtractor(settings.MODEL_NAME_QWEN)
    elif selected == "layoutlm":
        return LayoutLMv3Extractor(settings.MODEL_NAME_LAYOUTLM)
    elif selected == "mock":
        return MockDocumentExtractor()
    return MockDocumentExtractor()
