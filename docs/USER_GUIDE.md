# User Guide
## Enterprise Document Intelligence Platform

Welcome to the **Enterprise Document Intelligence Platform**. This guide explains how to upload, process, review, and export business documents using the Streamlit web dashboard.

---

## 1. Accessing the Platform

1. Ensure the backend API is running on `http://localhost:8000`.
2. Start the Streamlit application:
   ```powershell
   streamlit run frontend/app.py
   ```
3. Open your browser at `http://localhost:8501`.
4. Check the left sidebar to verify that **Backend API: Online** is displayed.

---

## 2. Ingesting Documents (Upload)

1. Click on **📤 Upload Documents** in the sidebar.
2. Ensure the checkbox *"Automatically execute AI extraction immediately after upload"* is selected if you want instant processing.
3. Drag and drop your business files (PDF, PNG, JPG, or TIFF) into the upload box.
4. Click **🚀 Upload & Process All**.
5. The system will:
   - Validate magic byte file signatures.
   - Extract individual pages and render them at 200 DPI.
   - Apply OpenCV deskewing, noise filtering, and CLAHE contrast enhancement.
   - Run OCR and classify the document as an Invoice, Contract, or Form.
   - Extract structured JSON according to the category schema.
   - Evaluate confidence and assign an automated routing decision.

---

## 3. Inspecting Results & Visual Evidence

1. Navigate to **🔍 Document Processing** in the sidebar.
2. Select your document from the dropdown menu.
3. The screen is split into two interactive panes:
   - **Left Pane:** Displays high-resolution rendered page images with a page selector.
   - **Right Pane:** Displays overall confidence, routing decision, structured JSON, and granular field-level evidence (bounding boxes and confidence scores).

---

## 4. Human Review & Verification Workflow

When an extracted document has low confidence ($< 0.60$) or contains arithmetic anomalies (such as an invoice subtotal that doesn't sum to the total), it is routed to the **Human Review Queue**:

1. Navigate to **✍️ Human Review** in the sidebar.
2. Select a pending document from the review queue.
3. Review the **Flagged Reason** badge (e.g., *"Arithmetic discrepancy detected"*).
4. Inspect the original page image on the left side of the screen.
5. In the form on the right side, edit any uncertain field values.
6. Click **💾 Save Field Corrections** to update the record. Every change is logged in the **Modification Audit History** table.
7. Click **✅ Approve Extraction** when verified. The document status transitions to `completed`.
8. If the document is unreadable or corrupted, enter a reason and click **❌ Reject Document**.

---

## 5. Exporting Structured Data

1. Navigate to **📁 Extraction Results** in the sidebar.
2. Use the search bar or category/status filters to find the target document.
3. Select the document from the list.
4. Click any of the export action buttons:
   - **📄 Download JSON:** Formatted JSON matching the target schema.
   - **📊 Download CSV:** Tabular summary with a line items section.
   - **📗 Download Excel (.xlsx):** Multi-tab formatted Excel workbook containing a *"Document Summary"* sheet and a *"Line Items"* sheet.

---

## 6. Performance & Operational Monitoring

* **📊 Home Dashboard:** Monitor real-time document counts, category distributions, status pie charts, and average processing latency.
* **⚙️ Model and Evaluation:** Review active model configuration, confidence routing boundaries, and benchmark dataset metrics.
