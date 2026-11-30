from pathlib import Path
from backend.app.ocr.base_ocr import BaseOCREngine, OCRResult, OCRToken
from backend.app.ocr.native_pdf_ocr import NativePDFOCREngine
from backend.app.utils.logging import logger


class TesseractOCREngine(BaseOCREngine):
    """Tesseract OCR engine wrapper with graceful fallback to native PyMuPDF/OpenCV extraction."""

    def __init__(self):
        self._fallback = NativePDFOCREngine()
        self._tesseract_available = False
        try:
            import pytesseract  # type: ignore
            # Test if tesseract binary responds
            pytesseract.get_tesseract_version()
            self._tesseract_available = True
            logger.info("Tesseract binary successfully detected and active.")
        except Exception:
            logger.info("Tesseract binary not installed in PATH; using Native PyMuPDF OCR fallback.")

    def extract_from_image(self, image_path: Path) -> OCRResult:
        if self._tesseract_available:
            try:
                import pytesseract
                from PIL import Image

                img = Image.open(image_path)
                data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
                tokens = []
                confidences = []
                for i in range(len(data["text"])):
                    txt = data["text"][i].strip()
                    conf = float(data["conf"][i])
                    if txt and conf > 0:
                        x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
                        tokens.append(OCRToken(text=txt, bbox=[x, y, x + w, y + h], confidence=conf / 100.0))
                        confidences.append(conf / 100.0)

                raw_text = " ".join([t.text for t in tokens])
                avg_conf = sum(confidences) / len(confidences) if confidences else 0.0
                return OCRResult(raw_text=raw_text, tokens=tokens, average_confidence=avg_conf, engine="tesseract")
            except Exception as e:
                logger.warning(f"Tesseract execution error: {str(e)}; falling back to native engine.")
                return self._fallback.extract_from_image(image_path)

        return self._fallback.extract_from_image(image_path)

    def extract_from_pdf_page(self, pdf_path: Path, page_number: int) -> OCRResult:
        return self._fallback.extract_from_pdf_page(pdf_path, page_number)
