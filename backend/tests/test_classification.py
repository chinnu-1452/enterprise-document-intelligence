from backend.app.config import settings
from backend.app.ocr.ocr_factory import get_ocr_engine
from backend.app.classification.classifier import DocumentClassifier
from backend.app.schemas.invoice import InvoiceExtraction, InvoiceLineItem
from backend.app.schemas.contract import ContractExtraction
from backend.app.schemas.form import FormExtraction


def test_native_ocr_extraction():
    """Verify OCR engine extracts tokens, bounding boxes, and text from PDF."""
    sample_pdf = settings.SAMPLE_DIR / "sample_invoice.pdf"
    ocr = get_ocr_engine()
    result = ocr.extract_from_pdf_page(sample_pdf, page_number=1)

    assert len(result.raw_text) > 50
    assert len(result.tokens) > 10
    assert result.average_confidence > 0.80

    first_tok = result.tokens[0]
    assert len(first_tok.bbox) == 4
    assert first_tok.bbox[2] >= first_tok.bbox[0]
    assert first_tok.bbox[3] >= first_tok.bbox[1]


def test_document_classification_invoice():
    """Verify invoice text is correctly classified with high confidence and evidence."""
    sample_pdf = settings.SAMPLE_DIR / "sample_invoice.pdf"
    ocr = get_ocr_engine()
    res = ocr.extract_from_pdf_page(sample_pdf, 1)

    classification = DocumentClassifier.classify_text(res.raw_text)
    assert classification.predicted_type == "invoice"
    assert classification.confidence >= 0.70
    assert len(classification.evidence_keywords) > 0


def test_document_classification_contract():
    """Verify contract text is classified as contract."""
    sample_pdf = settings.SAMPLE_DIR / "sample_contract.pdf"
    ocr = get_ocr_engine()
    res = ocr.extract_from_pdf_page(sample_pdf, 1)

    classification = DocumentClassifier.classify_text(res.raw_text)
    assert classification.predicted_type == "contract"
    assert classification.confidence >= 0.70
    assert "agreement" in classification.evidence_keywords or "governing law" in classification.evidence_keywords


def test_document_classification_form():
    """Verify business form is classified as form."""
    sample_pdf = settings.SAMPLE_DIR / "sample_form.pdf"
    ocr = get_ocr_engine()
    res = ocr.extract_from_pdf_page(sample_pdf, 1)

    classification = DocumentClassifier.classify_text(res.raw_text)
    assert classification.predicted_type == "form"
    assert classification.confidence >= 0.65


def test_document_classification_unknown():
    """Verify random unrelated text produces an unknown classification."""
    random_text = "The quick brown fox jumps over the lazy dog in the sunny meadow."
    res = DocumentClassifier.classify_text(random_text)
    assert res.predicted_type == "unknown"


def test_schema_invoice_validation():
    """Verify Invoice Pydantic schema validation and line item calculation."""
    item = InvoiceLineItem(
        description="Software Maintenance",
        quantity=2.0,
        unit_price=500.0,
        line_total=1000.0,
    )
    invoice = InvoiceExtraction(
        invoice_number="INV-999",
        invoice_date="2026-11-10",
        vendor_name="Tech Corp",
        customer_name="Client Corp",
        subtotal=1000.0,
        tax_amount=180.0,
        total_amount=1180.0,
        line_items=[item],
    )
    assert invoice.total_amount == 1180.0
    assert len(invoice.line_items) == 1
    assert invoice.line_items[0].line_total == 1000.0


def test_schema_contract_validation():
    """Verify Contract Pydantic schema."""
    contract = ContractExtraction(
        contract_id="AGR-001",
        contract_title="Non-Disclosure Agreement",
        parties=["Party A", "Party B"],
        effective_date="2026-01-01",
        governing_law="Delaware",
    )
    assert contract.contract_title == "Non-Disclosure Agreement"
    assert len(contract.parties) == 2


def test_schema_form_validation():
    """Verify Form Pydantic schema."""
    form = FormExtraction(
        form_type="Vendor Application",
        applicant_name="John Doe",
        signature_present=True,
        identification_fields={"PAN": "ABCDE1234F"},
    )
    assert form.applicant_name == "John Doe"
    assert form.signature_present is True
