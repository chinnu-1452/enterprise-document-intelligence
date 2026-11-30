import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import streamlit as st
import pandas as pd
from frontend.utils.api_client import APIClient

st.set_page_config(page_title="Processing & Results | Document Intelligence", page_icon="🔍", layout="wide")

st.title("🔍 Document Processing & Visual Evidence")
st.caption("Inspect rendered document page images alongside extracted structured JSON and field-level spatial bounding boxes.")

docs = APIClient.list_documents()

if not docs:
    st.info("No documents found in the database. Please navigate to 'Upload Documents' to upload files.")
    st.stop()

# Document Selection
doc_options = {f"{d['original_filename']} ({d['id'][:8]}...) - [{d['predicted_type'].upper()}]": d['id'] for d in docs}
selected_label = st.selectbox("Select document to inspect:", list(doc_options.keys()))
selected_id = doc_options[selected_label]

doc = APIClient.get_document_details(selected_id)
results = APIClient.get_document_results(selected_id)

# Document Overview Header
col_m1, col_m2, col_m3, col_m4 = st.columns(4)
with col_m1:
    st.markdown(f"**Filename:** `{doc['original_filename']}`")
with col_m2:
    st.markdown(f"**Category:** `{doc['predicted_type'].upper()}`")
with col_m3:
    status_color = "green" if doc['processing_status'] == "completed" else "orange"
    st.markdown(f"**Status:** :{status_color}[{doc['processing_status'].upper()}]")
with col_m4:
    if st.button("⚡ Re-run Extraction Pipeline"):
        with st.spinner("Processing document..."):
            APIClient.process_document(selected_id)
            st.rerun()

st.divider()

# Main Visual & Data Split
col_img, col_data = st.columns([1, 1])

with col_img:
    st.subheader("🖼️ Document Page Preview")
    pages = doc.get("pages", [])
    if pages:
        page_nums = [p["page_number"] for p in pages]
        selected_page = st.selectbox("Page Navigator:", page_nums)
        img_url = APIClient.get_page_image_url(selected_id, selected_page, processed=True)
        st.image(img_url, caption=f"Page {selected_page} (Preprocessed)", use_container_width=True)
    else:
        st.warning("No rendered pages found for this document.")

with col_data:
    st.subheader("📋 Structured Extraction & Evidences")
    runs = results.get("extraction_runs", [])
    if runs:
        latest_run = runs[0]
        c_conf, c_dec, c_lat = st.columns(3)
        with c_conf:
            st.metric("Overall Confidence", f"{latest_run['overall_confidence']*100:.1f}%")
        with c_dec:
            st.metric("Routing Decision", latest_run['routing_decision'].upper())
        with c_lat:
            st.metric("Latency", f"{latest_run['latency_seconds']:.2f} s")

        tab_json, tab_fields = st.tabs(["Structured JSON", "Field Evidence Details"])

        with tab_json:
            st.json(latest_run["structured_json"])

        with tab_fields:
            fields_data = latest_run.get("fields", [])
            if fields_data:
                df_fields = pd.DataFrame(fields_data)
                df_fields["confidence_pct"] = (df_fields["confidence_score"] * 100).round(1).astype(str) + "%"
                st.dataframe(
                    df_fields[["field_name", "predicted_value", "confidence_pct", "page_number", "requires_review"]],
                    use_container_width=True,
                )
            else:
                st.info("No field evidences recorded.")
    else:
        st.warning("Document has not been processed through the AI extraction pipeline yet.")
        if st.button("Run Extraction Pipeline Now", type="primary"):
            with st.spinner("Extracting..."):
                APIClient.process_document(selected_id)
                st.rerun()
