import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import streamlit as st
from frontend.utils.api_client import APIClient

st.set_page_config(page_title="Upload Documents | Document Intelligence", page_icon="📤", layout="wide")

st.title("📤 Ingest & Preprocess Business Documents")
st.caption("Upload PDFs or image scans (PNG, JPG, TIFF). Automatically executes validation, page extraction, deskewing, and contrast enhancement.")

auto_process = st.checkbox("Automatically execute AI extraction immediately after upload", value=True)

uploaded_files = st.file_uploader(
    "Select or drag-and-drop document files:",
    type=["pdf", "png", "jpg", "jpeg", "tiff", "tif"],
    accept_multiple_files=True,
)

if uploaded_files:
    st.write(f"**{len(uploaded_files)} file(s) queued for upload.**")

    if st.button("🚀 Upload & Process All", type="primary"):
        progress_bar = st.progress(0)
        status_text = st.empty()

        for idx, f in enumerate(uploaded_files):
            status_text.text(f"Uploading and preprocessing: {f.name}...")
            try:
                res = APIClient.upload_document(
                    file_name=f.name,
                    file_bytes=f.getvalue(),
                    mime_type=f.type or "application/octet-stream",
                )
                doc = res.get("document", {})
                doc_id = doc.get("id")

                if auto_process and doc_id:
                    status_text.text(f"Running AI extraction pipeline on {f.name}...")
                    proc_res = APIClient.process_document(doc_id)
                    st.success(
                        f"✅ **{f.name}**: Uploaded & Processed! "
                        f"Category: **{proc_res.get('predicted_type')}** | "
                        f"Decision: **{proc_res.get('routing_decision')}** | "
                        f"Confidence: **{proc_res.get('overall_confidence', 0.0)*100:.1f}%**"
                    )
                else:
                    st.success(f"✅ **{f.name}**: Uploaded and rendered {len(doc.get('pages', []))} page(s)!")

            except Exception as e:
                st.error(f"❌ Failed to process {f.name}: {str(e)}")

            progress_bar.progress((idx + 1) / len(uploaded_files))

        status_text.text("Batch upload process completed.")

st.divider()
st.subheader("💡 Supported Document Types")
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown("**🧾 Invoices**")
    st.markdown("Extracts invoice numbers, dates, vendor & customer data, line item tables, taxes, and totals.")
with c2:
    st.markdown("**📜 Legal Contracts**")
    st.markdown("Extracts agreement titles, parties, effective/expiry dates, governing laws, and key clauses.")
with c3:
    st.markdown("**📝 Business Forms**")
    st.markdown("Extracts applicant metadata, addresses, identification IDs, checkboxes, and signatures.")
