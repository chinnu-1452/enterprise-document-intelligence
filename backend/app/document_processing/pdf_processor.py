from pathlib import Path
from typing import List, Dict, Any
import pymupdf

from backend.app.config import settings
from backend.app.document_processing.image_preprocessor import ImagePreprocessor
from backend.app.utils.logging import logger


class PDFProcessor:
    """Extracts pages from PDF files, renders high-resolution page images, and applies preprocessing."""

    @classmethod
    def process_pdf(
        cls, pdf_path: Path, output_dir: Path, dpi: int = settings.PDF_RENDER_DPI
    ) -> List[Dict[str, Any]]:
        """
        Split PDF into pages, render each page to an image, and apply preprocessing.
        Returns a list of structured page metadata.
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        output_dir.mkdir(parents=True, exist_ok=True)
        results: List[Dict[str, Any]] = []

        try:
            doc = pymupdf.open(str(pdf_path))
            total_pages = len(doc)
            pages_to_process = min(total_pages, settings.MAX_PAGES_PER_DOCUMENT)
            if total_pages > settings.MAX_PAGES_PER_DOCUMENT:
                logger.info(
                    f"Document has {total_pages} page(s); processing first {pages_to_process} pages for efficiency."
                )
            else:
                logger.info(f"Processing PDF '{pdf_path.name}' with {total_pages} page(s) at {dpi} DPI.")

            for page_idx in range(pages_to_process):
                page_num = page_idx + 1
                page = doc.load_page(page_idx)

                # Render page to Pixmap image
                pix = page.get_pixmap(dpi=dpi)
                raw_image_filename = f"page_{page_num}_raw.png"
                raw_image_path = output_dir / raw_image_filename
                pix.save(str(raw_image_path))

                # Also extract native text layer if available
                native_text = page.get_text("text").strip()

                # Run image preprocessing (denoise, deskew, contrast)
                proc_image_filename = f"page_{page_num}_proc.png"
                proc_image_path = output_dir / proc_image_filename
                preprocess_meta = ImagePreprocessor.process_file(
                    input_image_path=raw_image_path,
                    output_image_path=proc_image_path
                )

                results.append({
                    "page_number": page_num,
                    "width": pix.width,
                    "height": pix.height,
                    "raw_image_path": str(raw_image_path),
                    "processed_image_path": str(proc_image_path),
                    "native_text": native_text,
                    "has_native_text": len(native_text) > 20,
                    "preprocessing": preprocess_meta,
                })

            doc.close()
            return results

        except Exception as e:
            logger.error(f"Failed to process PDF '{pdf_path}': {str(e)}", exc_info=True)
            raise RuntimeError(f"PDF processing failed: {str(e)}") from e

    @classmethod
    def process_single_image(
        cls, image_path: Path, output_dir: Path
    ) -> List[Dict[str, Any]]:
        """
        Standardize single uploaded image (PNG/JPG/TIFF) into a page structure.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        raw_target = output_dir / f"page_1_raw{image_path.suffix.lower()}"
        
        # Copy or save raw
        with open(image_path, "rb") as f_in, open(raw_target, "wb") as f_out:
            f_out.write(f_in.read())

        proc_target = output_dir / "page_1_proc.png"
        preprocess_meta = ImagePreprocessor.process_file(
            input_image_path=raw_target,
            output_image_path=proc_target
        )

        return [{
            "page_number": 1,
            "width": preprocess_meta["original_width"],
            "height": preprocess_meta["original_height"],
            "raw_image_path": str(raw_target),
            "processed_image_path": str(proc_target),
            "native_text": "",
            "has_native_text": False,
            "preprocessing": preprocess_meta,
        }]
