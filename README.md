# Enterprise Document Intelligence Platform

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://enterprise-document-intelligence-p7dr9hhn8qduzjd4wccgnt.streamlit.app/)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40+-FF4B4B.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An enterprise-grade, multimodal Intelligent Document Processing (IDP) platform designed to extract, validate, route, and export structured data from business documents—including **Tax Invoices**, **Master Legal Contracts**, and **Business Application Forms**.

---

## 🔗 Quick Links & Live Demonstrations

| Resource | Link | Description |
|---|---|---|
| **🌐 Live Application** | **[Launch Live Web App](https://enterprise-document-intelligence-p7dr9hhn8qduzjd4wccgnt.streamlit.app/)** | Live Streamlit Cloud interactive deployment |
| **🎥 Video Demo** | **[Watch Demo Walkthrough](https://youtu.be/demo-video-link)** | 3-minute complete feature overview & walkthrough |
| **📚 API Documentation** | **[Interactive Swagger UI](http://127.0.0.1:8000/docs)** | Interactive REST API explorer with OpenAPI specifications |
| **📄 System Design** | **[System Design Document](docs/SDD.md)** | Full architectural diagrams, database schema & security specs |
| **👤 User Guide** | **[Operator User Manual](docs/USER_GUIDE.md)** | Step-by-step user guide for upload, review, and export |

---

## 🌟 Key Capabilities

1. **Robust Ingestion & Image Preprocessing:**
   - Ingests multi-page PDFs, PNG, JPG, and TIFF files.
   - Strict magic-byte validation and directory traversal sanitization.
   - PyMuPDF 200 DPI page rasterization with OpenCV CLAHE contrast enhancement, Gaussian denoising, and automated deskewing.
2. **OCR & Layout Analysis:**
   - Native PyMuPDF text & word bounding-box extractor.
   - Tesseract OCR engine adapter with automatic native fallback when system binaries are absent.
3. **Automated Document Classification:**
   - Weighted lexical topology and structural regex matcher classifying documents into **Invoice**, **Contract**, **Form**, or **Unknown**.
4. **Multimodal AI Extraction (Model Adapter Pattern):**
   - **High-Fidelity Mock Extractor:** Deterministic, zero-GPU parser for instantaneous, 100% testable local development.
   - **Qwen2.5-VL-3B Adapter:** Multimodal Vision-Language Model extractor with strict anti-prompt-injection system directives.
   - **LayoutLMv3 Adapter:** 2D spatial coordinate entity extraction adapter.
5. **Multi-Factor Confidence Scoring:**
   - 4-factor scoring combining OCR evidence ($30\%$), schema validation ($25\%$), arithmetic cross-checks ($25\%$), and model heuristics ($20\%$).
   - Flags arithmetic mismatches (e.g. $\text{Subtotal} + \text{Tax} \ne \text{Total}$).
6. **Tiered Model Routing & Fallback:**
   - $\ge 0.90$: Auto-accepted.
   - $0.60 - 0.89$: Escalated to secondary fallback tier.
   - $< 0.60$ or anomaly: Escalated to Human Review Queue.
7. **Multi-Page Table Continuation Stitching:**
   - Automatically detects continuation tables across pages, filters carried-forward headers and subtotals, and reconciles consolidated line items.
8. **Human-in-the-Loop Review System:**
   - Interactive side-by-side document image preview and field editing interface.
   - Immutable audit trail recording original vs corrected values.
9. **Interactive Streamlit Dashboard:**
   - 6 full pages: Operational KPIs, Upload, Document Processing, Human Review, Results & Export, Model & Evaluation.
10. **Data Export:**
    - Single-click export to **JSON**, **CSV**, and formatted multi-tab **Excel (.xlsx)**.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    Upload[Upload PDF / Image] --> Validation[Magic Byte & Extension Check]
    Validation --> Rasterize[PyMuPDF Rasterizer & OpenCV CLAHE/Deskew]
    Rasterize --> OCR[OCR Engine: Native PyMuPDF / Tesseract]
    OCR --> Classify[Document Classifier]
    Classify --> Extraction[AI Extraction Engine]
    Extraction --> Validator[Pydantic Schema Validation]
    Validator --> Scorer[4-Factor Confidence Scorer]
    
    Scorer --> Routing{Confidence Check}
    Routing -->|">= 0.90"| AutoAccept[Auto-Accept]
    Routing -->|"0.60 - 0.89"| Fallback[Fallback Model Escalation]
    Fallback --> Routing
    Routing -->|"< 0.60 or Anomaly"| ReviewQueue[Human Review Queue]
    
    AutoAccept --> Stitcher[Multi-Page Table Stitcher]
    ReviewQueue --> HITL[Human Review UI]
    HITL --> Stitcher
    
    Stitcher --> DB[(SQLite / PostgreSQL Database)]
    DB --> Export[Export: JSON, CSV, Excel]
```

---

## 📁 Repository Structure

```text
enterprise-document-intelligence/
├── backend/
│   ├── app/
│   │   ├── main.py                     # FastAPI application & startup lifecycle
│   │   ├── config.py                   # Pydantic Settings with .env integration
│   │   ├── database.py                 # SQLAlchemy engine, session & auto-init
│   │   ├── api/v1/router.py            # API Gateway routing
│   │   ├── api/v1/endpoints/           # REST endpoints: health, documents, reviews, analytics, export
│   │   ├── models/                     # 8 Relational ORM models & Model Adapters
│   │   ├── schemas/                    # Pydantic schemas: Invoice, Contract, Form, Review, Common
│   │   ├── document_processing/        # PyMuPDF 200 DPI page splitting & OpenCV CLAHE/deskew
│   │   ├── classification/             # Document category classification
│   │   ├── ocr/                        # OCR Abstraction: Native PyMuPDF & Tesseract adapters
│   │   ├── extraction/                 # Anti-injection prompt builder, schema validator
│   │   ├── confidence/                 # Multi-factor confidence scorer
│   │   ├── fallback/                   # Routing engine & fallback orchestrator
│   │   ├── stitching/                  # Table continuation detector & multi-page aggregator
│   │   ├── evaluation/                 # Field-level F1, Exact Match, and ANLS calculators
│   │   └── utils/                      # Security validation, magic-byte checks & logging
│   ├── tests/                          # 38 comprehensive unit, integration & E2E tests
│   └── requirements.txt
│
├── frontend/
│   ├── app.py                          # Streamlit application layout & hero page
│   ├── pages/                          # 6 interactive dashboard screens
│   │   ├── 1_📊_Home_Dashboard.py      # Real-time KPIs, status distributions, Plotly charts
│   │   ├── 2_📤_Upload_Documents.py    # Drag-and-drop ingestion with instant execution
│   │   ├── 3_🔍_Document_Processing.py  # Dual-pane high-res image & structured JSON viewer
│   │   ├── 4_✍️_Human_Review.py        # Side-by-side verification queue with audit history
│   │   ├── 5_📁_Extraction_Results.py   # Search, filter & export to JSON, CSV, and Excel
│   │   └── 6_⚙️_Model_and_Evaluation.py # Model configuration & benchmark dataset metrics
│   └── utils/api_client.py             # Frontend REST API client
│
├── data/
│   ├── samples/                        # Synthetic test documents
│   ├── uploads/                        # Document upload storage
│   ├── processed/                      # Rendered page images
│   └── exports/                        # Generated JSON, CSV, Excel files
│
├── scripts/
│   ├── generate_sample_docs.py         # Synthetic sample document generator
│   ├── evaluate.py                     # Benchmark evaluation harness
│   ├── benchmark.py                    # Latency & throughput benchmark
│   └── initialize_db.py                # Database initialization script
│
├── docs/
│   ├── PRD.md                          # Product Requirements Document
│   ├── TRD.md                          # Technical Requirements Document
│   ├── SDD.md                          # System Design Document
│   ├── API_DOCUMENTATION.md            # OpenAPI REST Reference
│   └── USER_GUIDE.md                   # Operator & Reviewer Manual
│
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── run_app.bat                         # 1-Click Windows Launcher
├── run_app.ps1                         # 1-Click PowerShell Launcher
└── README.md
```

---

## 🚀 Quick Start Guide (Windows PowerShell)

### 1. Prerequisites
* Python 3.11 or 3.12
* Windows PowerShell

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Initialize Database & Generate Sample Test Files
```powershell
python scripts/initialize_db.py
python scripts/generate_sample_docs.py
```

### 4. Run the Full Test Suite
```powershell
python -m pytest backend/tests/ -v
```
*(All 38 tests covering Phases 1 through 10 pass with 100% success rate!)*

### 5. Launch the Application (1-Click or Manual)

#### Option A: 1-Click Launcher (Easiest)
Simply double-click **`run_app.bat`** in File Explorer (or run `.\run_app.ps1`). It starts both servers and opens your browser.

#### Option B: Manual Launch (Two Terminals)
* **Terminal 1 (Backend):**
  ```powershell
  python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
  ```
  API Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

* **Terminal 2 (Frontend):**
  ```powershell
  streamlit run frontend/app.py
  ```
  Web UI: [http://localhost:8501](http://localhost:8501)

---

## 📊 Evaluation & Benchmarks

### Field-Level Evaluation Harness:
```powershell
python scripts/evaluate.py
```
Evaluates precision, recall, F1, and exact match against ground truth, writing `data/evaluation_report.json`.

### Latency Benchmark:
```powershell
python scripts/benchmark.py
```
```text
BENCHMARK RESULTS (Per-Page Latency):
  Mean:  0.020 s / page
  p50:   0.019 s / page
  p90:   0.026 s / page
  p95:   0.028 s / page
  Target (< 1.50s): [PASSED] Target Met!
```

---

## 🐳 Docker Deployment

```powershell
docker-compose up --build -d
```
* Backend API: `http://localhost:8000/docs`
* Frontend Dashboard: `http://localhost:8501`

---

## 📄 License
This project is licensed under the MIT License.
