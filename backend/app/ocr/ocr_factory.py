from backend.app.ocr.base_ocr import BaseOCREngine, OCRResult, OCRToken
from backend.app.ocr.tesseract_ocr import TesseractOCREngine
from backend.app.ocr.native_pdf_ocr import NativePDFOCREngine


def get_ocr_engine(engine_name: str = "auto") -> BaseOCREngine:
    """Factory creating and returning the requested or optimal OCR engine."""
    if engine_name == "native":
        return NativePDFOCREngine()
    elif engine_name == "tesseract":
        return TesseractOCREngine()
    # "auto" defaults to TesseractOCREngine (which auto-falls back to native if tesseract is absent)
    return TesseractOCREngine()
