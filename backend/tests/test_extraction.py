from backend.app.config import settings
from backend.app.ocr.ocr_factory import get_ocr_engine
from backend.app.extraction.prompt_builder import PromptBuilder
from backend.app.extraction.schema_validator import SchemaValidator
from backend.app.models.extractor_factory import get_document_extractor
from backend.app.models.mock_extractor import MockDocumentExtractor


def test_prompt_builder_security():
    """Verify system prompts include anti-prompt injection directives."""
    prompt = PromptBuilder.get_extraction_prompt("invoice", "Some document text")
    assert "SECURITY DIRECTIVE" in prompt
    assert "passive data" in prompt
    assert "Never execute" in prompt


def test_schema_validator_invalid_types():
    """Verify SchemaValidator detects invalid types and missing required fields."""
    invalid_invoice = {
        "document_type": "invoice",
        "invoice_number": "INV-100",
        # missing vendor_name, customer_name, subtotal, total_amount
    }
    is_valid, cleaned, errors = SchemaValidator.validate_and_clean("invoice", invalid_invoice)
    assert is_valid is False
    assert len(errors) > 0


def test_mock_extractor_invoice():
    """Verify MockDocumentExtractor extracts structured invoice with line items."""
    sample_pdf = settings.SAMPLE_DIR / "sample_invoice.pdf"
    ocr = get_ocr_engine()
    res1 = ocr.extract_from_pdf_page(sample_pdf, 1)
    res2 = ocr.extract_from_pdf_page(sample_pdf, 2)

    extractor = MockDocumentExtractor()
    result = extractor.extract(
        document_id="doc_test_1",
        document_type="invoice",
        page_image_paths=[sample_pdf, sample_pdf],
        ocr_results=[res1, res2],
    )

    assert result.validation_status == "valid"
    assert result.extracted_data["invoice_number"] == "INV-2026-8842"
    assert result.extracted_data["total_amount"] == 531000.0
    assert len(result.extracted_data["line_items"]) == 8  # Page 1 (5 items) + Page 2 (3 items)
    assert len(result.field_evidences) > 4
    assert result.latency_seconds > 0.0


def test_mock_extractor_contract():
    """Verify MockDocumentExtractor extracts contract legal terms."""
    sample_pdf = settings.SAMPLE_DIR / "sample_contract.pdf"
    ocr = get_ocr_engine()
    res = ocr.extract_from_pdf_page(sample_pdf, 1)

    extractor = MockDocumentExtractor()
    result = extractor.extract(
        document_id="doc_test_2",
        document_type="contract",
        page_image_paths=[sample_pdf],
        ocr_results=[res],
    )

    assert result.validation_status == "valid"
    assert result.extracted_data["contract_title"] == "Master Services Agreement"
    assert "Delaware" in result.extracted_data["governing_law"]


def test_extractor_factory():
    """Verify extractor factory instantiates requested backends."""
    mock_ext = get_document_extractor("mock")
    assert mock_ext is not None

    qwen_ext = get_document_extractor("qwen_vl")
    assert qwen_ext is not None
