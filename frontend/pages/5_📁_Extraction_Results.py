import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import streamlit as st
import pandas as pd
from frontend.utils.api_client import APIClient

st.set_page_config(page_title="Extraction Results | Document Intelligence", page_icon="📁", layout="wide")

st.title("📁 Verified Extraction Results & Data Export")
st.caption("Search, filter, inspect, and export verified structured records in JSON, CSV, and formatted Excel (.xlsx).")

col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    search_query = st.text_input("🔍 Search by filename:", value="")
with col_f2:
    filter_type = st.selectbox("Document Category:", ["All", "Invoice", "Contract", "Form"])
with col_f3:
    filter_status = st.selectbox("Processing Status:", ["All", "Completed", "Review_Needed", "Failed", "Uploaded"])

docs = APIClient.list_documents(doc_type=filter_type, status=filter_status)

if search_query:
    docs = [d for d in docs if search_query.lower() in d["original_filename"].lower()]

if not docs:
    st.info("No matching documents found.")
    st.stop()

# Document Table
df_docs = pd.DataFrame(docs)
display_cols = ["id", "original_filename", "predicted_type", "processing_status", "created_at"]
st.dataframe(df_docs[display_cols], use_container_width=True)

st.divider()

# Selection for Export & Inspection
st.subheader("📥 Export Document Record")
selected_doc_id = st.selectbox("Select document to export:", [d["id"] for d in docs], format_func=lambda x: next((d["original_filename"] for d in docs if d["id"] == x), x))

results = APIClient.get_document_results(selected_doc_id)
runs = results.get("extraction_runs", [])

if runs:
    latest_run = runs[0]
    data = latest_run.get("structured_json", {})

    st.markdown(f"**Selected:** `{results.get('filename')}` | **Category:** `{results.get('predicted_type')}` | **Status:** `{results.get('processing_status')}`")

    # Download Buttons Row
    c_json, c_csv, c_xlsx = st.columns(3)
    with c_json:
        json_url = APIClient.get_export_url(selected_doc_id, "json")
        st.markdown(f'<a href="{json_url}" target="_blank"><button style="width:100%; padding:8px; border-radius:4px; background-color:#3B82F6; color:white; border:none; cursor:pointer;">📄 Download JSON</button></a>', unsafe_allow_html=True)
    with c_csv:
        csv_url = APIClient.get_export_url(selected_doc_id, "csv")
        st.markdown(f'<a href="{csv_url}" target="_blank"><button style="width:100%; padding:8px; border-radius:4px; background-color:#10B981; color:white; border:none; cursor:pointer;">📊 Download CSV</button></a>', unsafe_allow_html=True)
    with c_xlsx:
        xlsx_url = APIClient.get_export_url(selected_doc_id, "excel")
        st.markdown(f'<a href="{xlsx_url}" target="_blank"><button style="width:100%; padding:8px; border-radius:4px; background-color:#6366F1; color:white; border:none; cursor:pointer;">📗 Download Excel (.xlsx)</button></a>', unsafe_allow_html=True)

    st.subheader("Visual JSON Preview")
    st.json(data)
else:
    st.warning("This document has not been processed through the extraction pipeline yet.")
