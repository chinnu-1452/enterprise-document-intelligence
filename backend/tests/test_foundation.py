from backend.app.config import settings
from backend.app.models.db_models import Document, DocumentPage, ExtractionRun, ReviewTask, AuditLog


def test_config_paths():
    """Verify application configuration paths and defaults."""
    assert settings.PROJECT_NAME == "Enterprise Document Intelligence"
    assert settings.API_V1_STR == "/api/v1"
    assert settings.CONFIDENCE_AUTO_ACCEPT == 0.90
    assert settings.CONFIDENCE_FALLBACK == 0.60
    assert "pdf" in settings.ALLOWED_EXTENSIONS
    assert settings.DATA_DIR.exists()


def test_root_endpoint(client):
    """Verify the root status endpoint returns valid metadata."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert data["project"] == settings.PROJECT_NAME
    assert data["docs_url"] == "/docs"


def test_health_endpoint(client):
    """Verify health endpoint reports online status and database connectivity."""
    response = client.get(f"{settings.API_V1_STR}/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database_connected"] is True
    assert "invoice" in data["supported_document_types"]
    assert "contract" in data["supported_document_types"]
    assert "form" in data["supported_document_types"]


def test_database_models_crud(db_session):
    """Verify full CRUD capability and relationships across database models."""
    # 1. Create a Document
    doc = Document(
        original_filename="sample_invoice.pdf",
        file_hash="abc123hash",
        file_type="application/pdf",
        file_size_bytes=102400,
        file_path="data/uploads/sample_invoice.pdf",
        predicted_type="invoice",
        classification_confidence=0.95,
        processing_status="uploaded",
    )
    db_session.add(doc)
    db_session.commit()
    db_session.refresh(doc)
    assert doc.id is not None

    # 2. Add a Document Page
    page = DocumentPage(
        document_id=doc.id,
        page_number=1,
        width=1200,
        height=1600,
        raw_image_path="data/processed/page_1.png",
    )
    db_session.add(page)
    db_session.commit()
    db_session.refresh(doc)
    assert len(doc.pages) == 1
    assert doc.pages[0].page_number == 1

    # 3. Add an Extraction Run
    run = ExtractionRun(
        document_id=doc.id,
        model_backend="mock",
        overall_confidence=0.92,
        routing_decision="auto_accept",
        structured_json={"invoice_number": "INV-1001", "total_amount": 1000.0},
    )
    db_session.add(run)
    db_session.commit()
    db_session.refresh(doc)
    assert len(doc.extraction_runs) == 1
    assert doc.extraction_runs[0].routing_decision == "auto_accept"

    # 4. Add a Review Task
    review = ReviewTask(
        document_id=doc.id,
        extraction_run_id=run.id,
        review_status="pending",
        priority="normal",
    )
    db_session.add(review)
    db_session.commit()
    db_session.refresh(doc)
    assert len(doc.review_tasks) == 1

    # 5. Add an Audit Log
    audit = AuditLog(
        document_id=doc.id,
        action_type="upload",
        details_json={"filename": "sample_invoice.pdf"},
    )
    db_session.add(audit)
    db_session.commit()
    db_session.refresh(doc)
    assert len(doc.audit_logs) == 1
