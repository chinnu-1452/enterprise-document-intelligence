from pathlib import Path
import pytest
from backend.app.config import settings
from backend.app.utils.security import sanitize_filename, validate_file_signature, compute_file_hash
from backend.app.document_processing.image_preprocessor import ImagePreprocessor
from backend.app.document_processing.pdf_processor import PDFProcessor


def test_sanitize_filename_traversal():
    """Verify filename sanitization eliminates directory traversal characters."""
    dangerous = "../../etc/passwd/invoice.pdf"
    clean = sanitize_filename(dangerous)
    assert "/" not in clean
    assert ".." not in clean
    assert clean.endswith("invoice.pdf")


def test_validate_file_signature():
    """Verify magic bytes validation correctly distinguishes valid and invalid files."""
    valid_pdf_bytes = b"%PDF-1.7\n%some binary data"
    is_valid, msg = validate_file_signature(valid_pdf_bytes, "invoice.pdf")
    assert is_valid is True

    fake_pdf_bytes = b"This is plain text pretending to be pdf"
    is_valid_fake, msg_fake = validate_file_signature(fake_pdf_bytes, "invoice.pdf")
    assert is_valid_fake is False


def test_image_preprocessing_pipeline(tmp_path):
    """Verify OpenCV preprocessing executes deskew, denoise, and contrast enhancement."""
    sample_img = settings.SAMPLE_DIR / "sample_invoice.png"
    assert sample_img.exists()

    output_img = tmp_path / "proc_sample.png"
    meta = ImagePreprocessor.process_file(sample_img, output_img)

    assert output_img.exists()
    assert meta["original_width"] > 0
    assert meta["original_height"] > 0
    assert meta["denoised"] is True
    assert meta["contrast_enhanced"] is True


def test_pdf_page_rendering_and_metadata(tmp_path):
    """Verify PyMuPDF renders multi-page PDF pages to images and extracts metadata."""
    sample_pdf = settings.SAMPLE_DIR / "sample_invoice.pdf"
    assert sample_pdf.exists()

    pages = PDFProcessor.process_pdf(sample_pdf, tmp_path, dpi=150)
    assert len(pages) == 2  # Sample invoice is 2 pages

    for page in pages:
        assert page["page_number"] in [1, 2]
        assert Path(page["raw_image_path"]).exists()
        assert Path(page["processed_image_path"]).exists()
        assert page["width"] > 0
        assert page["height"] > 0
        assert page["has_native_text"] is True


def test_upload_pdf_api(client):
    """Verify uploading a multi-page PDF renders pages and returns 201 Created."""
    sample_pdf = settings.SAMPLE_DIR / "sample_invoice.pdf"
    with open(sample_pdf, "rb") as f:
        response = client.post(
            f"{settings.API_V1_STR}/documents/upload",
            files={"file": ("sample_invoice.pdf", f, "application/pdf")},
        )

    assert response.status_code == 201
    data = response.json()
    assert data["message"] == "Document uploaded and preprocessed successfully."
    doc = data["document"]
    assert doc["original_filename"] == "sample_invoice.pdf"
    assert len(doc["pages"]) == 2

    # Verify page image retrieval endpoint
    doc_id = doc["id"]
    page_img_resp = client.get(f"{settings.API_V1_STR}/documents/{doc_id}/page-image/1")
    assert page_img_resp.status_code == 200
    assert page_img_resp.headers["content-type"] == "image/png"


def test_upload_image_api(client):
    """Verify uploading a single PNG image creates a single-page document."""
    sample_img = settings.SAMPLE_DIR / "sample_invoice.png"
    with open(sample_img, "rb") as f:
        response = client.post(
            f"{settings.API_V1_STR}/documents/upload",
            files={"file": ("sample_invoice.png", f, "image/png")},
        )

    assert response.status_code == 201
    data = response.json()
    doc = data["document"]
    assert doc["original_filename"] == "sample_invoice.png"
    assert len(doc["pages"]) == 1


def test_upload_invalid_extension(client):
    """Verify that uploading an unsupported file extension is rejected with 400 Bad Request."""
    response = client.post(
        f"{settings.API_V1_STR}/documents/upload",
        files={"file": ("malicious_script.exe", b"binary content", "application/octet-stream")},
    )
    assert response.status_code == 400
    assert "not supported" in response.json()["detail"]


def test_upload_spoofed_file_content(client):
    """Verify that a file with mismatched extension and content signature is rejected."""
    fake_pdf = b"Plain text file renamed to .pdf"
    response = client.post(
        f"{settings.API_V1_STR}/documents/upload",
        files={"file": ("fake_invoice.pdf", fake_pdf, "application/pdf")},
    )
    assert response.status_code == 400
    assert "Invalid file content signature" in response.json()["detail"]
