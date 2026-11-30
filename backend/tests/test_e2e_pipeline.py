from pathlib import Path
from backend.app.config import settings


def test_complete_e2e_upload_process_export_lifecycle(client):
    """
    End-to-End Test:
    Upload Multi-page Invoice -> Process -> Fetch Results -> Export JSON, CSV, Excel -> Analytics Update.
    """
    # 1. Upload
    sample_pdf = settings.SAMPLE_DIR / "sample_invoice.pdf"
    with open(sample_pdf, "rb") as f:
        up_resp = client.post(
            f"{settings.API_V1_STR}/documents/upload",
            files={"file": ("e2e_invoice.pdf", f, "application/pdf")},
        )
    assert up_resp.status_code == 201
    doc_id = up_resp.json()["document"]["id"]

    # 2. Process
    proc_resp = client.post(f"{settings.API_V1_STR}/documents/{doc_id}/process")
    assert proc_resp.status_code == 200
    pdata = proc_resp.json()
    assert pdata["predicted_type"] == "invoice"
    assert pdata["routing_decision"] == "auto_accept"

    # 3. Export JSON
    exp_json = client.get(f"{settings.API_V1_STR}/documents/{doc_id}/export?format=json")
    assert exp_json.status_code == 200
    assert exp_json.headers["content-type"] == "application/json"
    exported_data = exp_json.json()
    assert exported_data["invoice_number"] == "INV-2026-8842"
    assert len(exported_data["line_items"]) == 8

    # 4. Export CSV
    exp_csv = client.get(f"{settings.API_V1_STR}/documents/{doc_id}/export?format=csv")
    assert exp_csv.status_code == 200
    assert "text/csv" in exp_csv.headers["content-type"]
    assert "INV-2026-8842" in exp_csv.text

    # 5. Export Excel
    exp_xlsx = client.get(f"{settings.API_V1_STR}/documents/{doc_id}/export?format=excel")
    assert exp_xlsx.status_code == 200
    assert "spreadsheetml" in exp_xlsx.headers["content-type"]
    assert len(exp_xlsx.content) > 1000

    # 6. Analytics Verification
    analytics_resp = client.get(f"{settings.API_V1_STR}/analytics/dashboard")
    assert analytics_resp.status_code == 200
    kpis = analytics_resp.json()
    assert kpis["total_documents"] >= 1
    assert kpis["completed_documents"] >= 1
    assert "invoice" in kpis["documents_by_type"]

    # 7. Document Cleanup
    del_resp = client.delete(f"{settings.API_V1_STR}/documents/{doc_id}")
    assert del_resp.status_code == 204


def test_complete_e2e_contract_lifecycle(client):
    """End-to-End Test for legal contract extraction."""
    sample_pdf = settings.SAMPLE_DIR / "sample_contract.pdf"
    with open(sample_pdf, "rb") as f:
        up_resp = client.post(
            f"{settings.API_V1_STR}/documents/upload",
            files={"file": ("e2e_contract.pdf", f, "application/pdf")},
        )
    assert up_resp.status_code == 201
    doc_id = up_resp.json()["document"]["id"]

    proc_resp = client.post(f"{settings.API_V1_STR}/documents/{doc_id}/process")
    assert proc_resp.status_code == 200
    pdata = proc_resp.json()
    assert pdata["predicted_type"] == "contract"
    assert "Delaware" in pdata["structured_json"]["governing_law"]


def test_complete_e2e_form_lifecycle(client):
    """End-to-End Test for business form extraction."""
    sample_pdf = settings.SAMPLE_DIR / "sample_form.pdf"
    with open(sample_pdf, "rb") as f:
        up_resp = client.post(
            f"{settings.API_V1_STR}/documents/upload",
            files={"file": ("e2e_form.pdf", f, "application/pdf")},
        )
    assert up_resp.status_code == 201
    doc_id = up_resp.json()["document"]["id"]

    proc_resp = client.post(f"{settings.API_V1_STR}/documents/{doc_id}/process")
    assert proc_resp.status_code == 200
    pdata = proc_resp.json()
    assert pdata["predicted_type"] == "form"
    assert pdata["structured_json"]["applicant_name"] == "Rajesh Kumar Sharma"
