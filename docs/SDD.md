# System Design Document (SDD)
## Enterprise Document Intelligence Platform
### Intelligent Document Processing, Model Routing & Structured Data Extraction

---

## 1. System Architecture & High-Level Design

The Enterprise Document Intelligence Platform is designed with a decoupled, asynchronous-ready micro-modular architecture. It bridges computer vision, optical character recognition, multimodal foundation models, and human verification into an enterprise-ready pipeline.

```mermaid
flowchart TD
    Client[Client UI / Streamlit] --> API[FastAPI REST API Gateway]
    API --> DocService[Document Ingestion & Validation Service]
    DocService --> Preproc[PyMuPDF Page Rasterizer & OpenCV CLAHE/Deskew Engine]
    Preproc --> OCREngine[OCR Extraction: Native PyMuPDF / Tesseract]
    OCREngine --> Classifier[Document Classifier Engine]
    Classifier --> ExtractionEngine[AI Extraction Pipeline]
    
    subgraph ModelAdapters ["Model Adapter Tier"]
        MockExt[High-Fidelity Mock Extractor]
        QwenExt[Qwen2.5-VL-3B Multimodal Extractor]
        LayoutExt[LayoutLMv3 2D-Spatial Extractor]
    end
    
    ExtractionEngine --> ModelAdapters
    ModelAdapters --> Validator[Pydantic Schema Validator]
    Validator --> Scorer[Multi-Factor Confidence Scorer]
    
    Scorer --> Router{Confidence Routing Engine}
    Router -->|">= 0.90"| AutoAccept[Auto-Accept Extraction]
    Router -->|"0.60 - 0.89"| Fallback[Fallback Model Escalation]
    Fallback --> Router
    Router -->|"< 0.60 or Anomaly"| ReviewQueue[Human Review Queue]
    
    AutoAccept --> Stitcher[Table Stitcher & Multi-Page Aggregator]
    ReviewQueue --> HITL[Human Verification UI]
    HITL --> Stitcher
    
    Stitcher --> Database[(SQLAlchemy / SQLite / PostgreSQL)]
    Database --> Exporter[Export Service: JSON, CSV, Excel]
```

---

## 2. Core Components

### 2.1 Document Ingestion & Validation (`backend/app/document_processing/`)
* **Security Checks:** Enforces file size ceilings (50 MB default), extension whitelisting, and strict magic-byte file signature validation (`%PDF-`, `\x89PNG`, `\xff\xd8\xff`).
* **PyMuPDF Rasterizer:** Converts vector PDFs into high-resolution PNG page bitmaps at configurable DPI (default 200 DPI).
* **OpenCV Preprocessor:**
  - **Deskewing:** Computes the skew angle of text pixels using Otsu thresholding and `minAreaRect` contours, applying affine rotation to level text.
  - **Denoising:** Fast bilateral filtering eliminates scan artifacts while preserving sharp text borders.
  - **Contrast Normalization:** Applies CLAHE (Contrast Limited Adaptive Histogram Equalization) in LAB color space to recover faded or low-contrast text.

### 2.2 OCR Abstraction Layer (`backend/app/ocr/`)
* Standardizes token-level outputs into `OCRToken` (`text`, `bbox: [x0, y0, x1, y1]`, `confidence`).
* **Native PDF OCR Engine:** Leverages PyMuPDF direct text and word layout extraction with sub-millisecond latency.
* **Tesseract Engine Adapter:** Interfaces with Tesseract OCR with automatic fallback to native extraction if Tesseract is not installed in the operating system environment.

### 2.3 Document Classification Engine (`backend/app/classification/`)
* Employs a weighted lexical topology and structural regex matcher across domain dictionaries:
  - **Invoices:** `tax invoice`, `gstin`, `subtotal`, `grand total`, `line items`, `due date`.
  - **Contracts:** `master services agreement`, `governing law`, `parties involved`, `confidentiality`, `termination clause`.
  - **Forms:** `application form`, `applicant name`, `pan number`, `declaration`, `signature present`.
* Computes normalized classification confidence. If score < 0.45, safely classifies document as `unknown`.

### 2.4 Model Adapter Pattern (`backend/app/models/`)
* **`BaseDocumentExtractor`:** Abstract base class enforcing strict interface compatibility across all model backends.
* **`MockDocumentExtractor`:** High-fidelity, deterministic parser reading genuine OCR tokens and spatial bounding boxes. Enables zero-GPU, instantaneous testing.
* **`QwenVLExtractor`:** Production adapter for Qwen2.5-VL-3B multimodal vision tokens and constrained JSON generation.
* **`LayoutLMv3Extractor`:** 2D spatial layout adapter operating on bounding boxes normalized to [0, 1000].

### 2.5 Multi-Factor Confidence Scoring (`backend/app/confidence/`)
Calibrated confidence is calculated from 4 orthogonal dimensions:
$$C_{\text{field}} = 0.30 \cdot S_{\text{ocr}} + 0.25 \cdot S_{\text{schema}} + 0.25 \cdot S_{\text{arithmetic}} + 0.20 \cdot S_{\text{model}}$$

* **Arithmetic Cross-Check:** Enforces $\text{Subtotal} + \text{Tax} - \text{Discount} = \text{Total} \pm 1.0$. Mismatches flag anomalies and lower confidence below auto-acceptance.
* **Line Item Validation:** Verifies $\sum (\text{Qty} \times \text{Unit Price}) = \text{Line Total}$.

### 2.6 Table Continuation & Page Aggregator (`backend/app/stitching/`)
* Solves the multi-page split table problem.
* Checks column header similarity using Levenshtein distance ($>0.75$).
* Concatenates line items across consecutive pages while automatically discarding repeated header artifacts and carried-over subtotal rows.
* Re-sequences line items and updates document grand totals from terminal pages.

### 2.7 Human-in-the-Loop Review System (`backend/app/api/v1/endpoints/reviews.py`)
* Dedicated review queue storing pending tasks.
* Records each edit in an immutable `ReviewHistory` table (`original_value`, `corrected_value`, `reviewer_id`, `timestamp`).
* Seamless approve and reject state transitions.

---

## 3. Database Schema

* **`documents`:** Master file record, metadata, predicted category, status.
* **`document_pages`:** Rendered page image paths and dimensions.
* **`page_ocr_data`:** Raw text, token arrays, bounding boxes, OCR engine.
* **`extraction_runs`:** Model used, latency, overall confidence, structured JSON.
* **`extracted_fields`:** Granular field predictions, confidence, spatial bounding boxes.
* **`review_tasks`:** Human review queue items, priority, resolution status.
* **`review_history`:** Audit log of manual reviewer modifications.
* **`audit_logs`:** Global system audit trail for compliance.

---

## 4. Security & Privacy Architecture

1. **Untrusted Input Handling:** All uploaded documents and OCR text are treated strictly as untrusted data.
2. **Prompt-Injection Defense:** System prompts strictly forbid models from executing commands, following embedded URLs, or altering extraction logic based on text inside document images.
3. **Path Traversal Protection:** Filenames are sanitized, stripping `..`, slashes, and hazardous shell characters.
4. **Credential Isolation:** Secrets and API keys are stored exclusively in `.env` and loaded via `pydantic-settings`.
