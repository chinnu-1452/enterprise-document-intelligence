from pathlib import Path
from typing import List
import pymupdf
import cv2
import numpy as np

from backend.app.ocr.base_ocr import BaseOCREngine, OCRResult, OCRToken
from backend.app.utils.logging import logger


class NativePDFOCREngine(BaseOCREngine):
    """
    High-accuracy native extraction engine utilizing PyMuPDF vector and text layouts.
    Provides precise bounding boxes [x0, y0, x1, y1] for digital PDFs and fallback contour analysis for images.
    """

    def extract_from_pdf_page(self, pdf_path: Path, page_number: int) -> OCRResult:
        """Extract words, bounding boxes, and lines from native PDF page."""
        doc = pymupdf.open(str(pdf_path))
        page_idx = page_number - 1
        if page_idx < 0 or page_idx >= len(doc):
            doc.close()
            raise IndexError(f"Page {page_number} out of bounds for {pdf_path}")

        page = doc.load_page(page_idx)
        raw_text = page.get_text("text").strip()
        words_data = page.get_text("words")  # list of (x0, y0, x1, y1, "word", block_no, line_no, word_no)

        tokens: List[OCRToken] = []
        for item in words_data:
            x0, y0, x1, y1, word = item[0], item[1], item[2], item[3], item[4]
            tokens.append(
                OCRToken(
                    text=str(word),
                    bbox=[int(x0), int(y0), int(x1), int(y1)],
                    confidence=0.98,
                )
            )

        doc.close()
        avg_conf = 0.98 if tokens else 0.0
        return OCRResult(
            raw_text=raw_text,
            tokens=tokens,
            average_confidence=avg_conf,
            engine="native_pdf",
        )

    def extract_from_image(self, image_path: Path) -> OCRResult:
        """
        Extract text layout from an image.
        Detects text bounding boxes using OpenCV morphological gradient contour detection.
        """
        img_bgr = cv2.imread(str(image_path))
        if img_bgr is None:
            return OCRResult(raw_text="", tokens=[], average_confidence=0.0, engine="native_image_fallback")

        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        # Apply morphological gradient to detect text block contours
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 3))
        grad = cv2.morphologyEx(gray, cv2.MORPH_GRADIENT, kernel)
        _, thresh = cv2.threshold(grad, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)

        # Connect text regions horizontally
        connected = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        contours, _ = cv2.findContours(connected, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        tokens: List[OCRToken] = []
        for c in contours:
            x, y, w, h = cv2.boundingRect(c)
            # Filter noise
            if w > 10 and h > 6:
                tokens.append(
                    OCRToken(
                        text="",  # Image contour placeholder when external tesseract not available
                        bbox=[x, y, x + w, y + h],
                        confidence=0.85,
                    )
                )

        return OCRResult(
            raw_text="",
            tokens=tokens,
            average_confidence=0.85 if tokens else 0.0,
            engine="opencv_contour_analyzer",
        )
