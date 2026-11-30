from backend.app.config import settings
from backend.app.models.db_models import Document, DocumentPage, ExtractionRun, ReviewTask, ReviewHistory


def test_document_pipeline_execution_api(client):
    """Verify end-to-end processing execution through the REST API."""
    sample_pdf = settings.SAMPLE_DIR / "sample_invoice.pdf"
    with open(sample_pdf, "rb") as f:
        up_resp = client.post(
            f"{settings.API_V1_STR}/documents/upload",
            files={"file": ("sample_invoice.pdf", f, "application/pdf")},
        )
    assert up_resp.status_code == 201
    doc_id = up_resp.json()["document"]["id"]

    # Trigger processing
    proc_resp = client.post(f"{settings.API_V1_STR}/documents/{doc_id}/process")
    assert proc_resp.status_code == 200
    proc_data = proc_resp.json()
    assert proc_data["predicted_type"] == "invoice"
    assert proc_data["overall_confidence"] >= 0.85
    assert proc_data["structured_json"]["invoice_number"] == "INV-2026-8842"

    # Fetch results
    res_resp = client.get(f"{settings.API_V1_STR}/documents/{doc_id}/results")
    assert res_resp.status_code == 200
    res_data = res_resp.json()
    assert len(res_data["extraction_runs"]) == 1
    assert len(res_data["extraction_runs"][0]["fields"]) > 0


def test_human_review_workflow(client, db_session):
    """Verify human review queue listing, field correction, and approval lifecycle."""
    # Seed document, extraction run, and review task
    doc = Document(
        original_filename="uncertain_contract.pdf",
        file_hash="hash9988",
        file_type="application/pdf",
        file_size_bytes=50000,
        file_path="data/uploads/uncertain_contract.pdf",
        predicted_type="contract",
        processing_status="review_needed",
    )
    db_session.add(doc)
    db_session.commit()

    run = ExtractionRun(
        document_id=doc.id,
        model_backend="mock_vlm",
        overall_confidence=0.55,
        routing_decision="human_review",
        structured_json={"contract_title": "Draft Agreement", "governing_law": "Unknown"},
    )
    db_session.add(run)
    db_session.commit()

    task = ReviewTask(
        document_id=doc.id,
        extraction_run_id=run.id,
        review_status="pending",
        priority="normal",
        review_notes="Low confidence on legal clauses",
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    # 1. Fetch pending reviews
    list_resp = client.get(f"{settings.API_V1_STR}/reviews/pending")
    assert list_resp.status_code == 200
    pending_list = list_resp.json()
    assert len(pending_list) >= 1
    assert any(t["id"] == task.id for t in pending_list)

    # 2. Submit field correction
    correction_payload = {
        "corrections": [
            {"field_name": "governing_law", "corrected_value": "State of New York, USA"},
            {"field_name": "contract_title", "corrected_value": "Final Master Services Agreement"},
        ],
        "reviewer_id": "senior_legal_auditor",
        "notes": "Verified governing law against Clause 14",
    }
    update_resp = client.put(
        f"{settings.API_V1_STR}/reviews/{task.id}/corrections",
        json=correction_payload,
    )
    assert update_resp.status_code == 200
    updated_task = update_resp.json()
    assert updated_task["structured_json"]["governing_law"] == "State of New York, USA"
    assert len(updated_task["history"]) == 2

    # 3. Approve task
    approve_resp = client.post(f"{settings.API_V1_STR}/reviews/{task.id}/approve?reviewer_id=senior_legal_auditor")
    assert approve_resp.status_code == 200
    approved_data = approve_resp.json()
    assert approved_data["review_status"] == "approved"
    assert approved_data["assigned_to"] == "senior_legal_auditor"

    # Verify document processing_status transitioned to completed
    db_session.refresh(doc)
    assert doc.processing_status == "completed"
