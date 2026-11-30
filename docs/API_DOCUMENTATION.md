# REST API Documentation
## Enterprise Document Intelligence API (v1)

Base URL: `http://localhost:8000/api/v1`

---

## 1. System & Health

### `GET /health`
Returns system status, active database connectivity, and configured model backend.

**Response (200 OK):**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "development",
  "database_connected": true,
  "supported_document_types": ["invoice", "contract", "form"],
  "active_model_backend": "mock",
  "timestamp": "2026-11-16T11:00:00Z"
}
```

---

## 2. Documents Management

### `POST /documents/upload`
Upload a business document (PDF, PNG, JPG, TIFF). Automatically validates file header bytes, renders page bitmaps, and applies OpenCV deskewing/contrast enhancement.

* **Content-Type:** `multipart/form-data`
* **Form Field:** `file` (binary)

**Response (201 Created):**
```json
{
  "message": "Document uploaded and preprocessed successfully.",
  "document": {
    "id": "d24e421767314785a9c736b9f77f7c60",
    "original_filename": "sample_invoice.pdf",
    "file_type": "application/pdf",
    "file_size_bytes": 102400,
    "predicted_type": "unknown",
    "classification_confidence": 0.0,
    "processing_status": "preprocessing_completed",
    "error_message": null,
    "created_at": "2026-11-16T11:05:00Z",
    "updated_at": "2026-11-16T11:05:00Z",
    "pages": [
      {
        "id": "p1_id",
        "page_number": 1,
        "width": 1653,
        "height": 2339,
        "raw_image_path": "data/processed/doc_id/page_1_raw.png",
        "processed_image_path": "data/processed/doc_id/page_1_proc.png"
      }
    ]
  }
}
```

### `GET /documents`
List documents with optional filtering and pagination.

* **Query Parameters:**
  - `skip` (int, default 0)
  - `limit` (int, default 50)
  - `doc_type` (str, optional: `invoice`, `contract`, `form`)
  - `status` (str, optional: `completed`, `review_needed`, `failed`)

### `GET /documents/{document_id}`
Retrieve complete metadata and rendered page list for a specific document.

### `POST /documents/{document_id}/process`
Trigger end-to-end processing pipeline on an uploaded document (OCR $\to$ Classification $\to$ AI Extraction $\to$ Table Stitching $\to$ Confidence Scoring $\to$ Routing).

**Response (200 OK):**
```json
{
  "message": "Processing executed successfully.",
  "document_id": "d24e421767314785a9c736b9f77f7c60",
  "extraction_run_id": "run_9988",
  "predicted_type": "invoice",
  "routing_decision": "auto_accept",
  "overall_confidence": 0.9776,
  "latency_seconds": 0.057,
  "structured_json": {
    "document_type": "invoice",
    "invoice_number": "INV-2026-8842",
    "invoice_date": "2026-11-10",
    "vendor_name": "Apex Global Technologies Pvt Ltd",
    "customer_name": "Nexus Enterprise Solutions Corp",
    "subtotal": 450000.0,
    "tax_amount": 81000.0,
    "total_amount": 531000.0,
    "currency": "INR",
    "line_items": [
      {
        "item_number": 1,
        "description": "Cloud Architecture Consulting",
        "quantity": 10.0,
        "unit_price": 12000.0,
        "line_total": 120000.0
      }
    ]
  }
}
```

### `GET /documents/{document_id}/results`
Retrieve extraction runs and spatial field bounding boxes.

### `GET /documents/{document_id}/page-image/{page_number}`
Stream high-resolution rendered PNG image of a document page.
* **Query Parameter:** `processed` (bool, default `true`)

### `GET /documents/{document_id}/export?format={json|csv|excel}`
Export validated structured records in JSON, CSV, or formatted multi-sheet Excel `.xlsx`.

### `DELETE /documents/{document_id}`
Delete document and cascade-delete all associated database records and files.

---

## 3. Human Review Queue

### `GET /reviews/pending`
Retrieve all review tasks awaiting verification.

### `GET /reviews/{review_id}`
Retrieve detailed review task with structured JSON and field history.

### `PUT /reviews/{review_id}/corrections`
Submit human corrections to extracted fields.
* **Body:**
```json
{
  "corrections": [
    {"field_name": "total_amount", "corrected_value": 531000.0}
  ],
  "reviewer_id": "operator_jane",
  "notes": "Verified against stamped seal"
}
```

### `POST /reviews/{review_id}/approve`
Approve extraction, transitioning document status to `completed`.

### `POST /reviews/{review_id}/reject`
Reject extraction, marking document status as `failed`.

---

## 4. Operational Analytics

### `GET /analytics/dashboard`
Returns live operational KPIs:
* Total documents, completed, pending review, failed
* Average processing latency (seconds)
* Average cost per page (USD)
* Fallback and human review rates
* Categorical distributions by document type and status
