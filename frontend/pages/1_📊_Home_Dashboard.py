import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import streamlit as st
import pandas as pd
import plotly.express as px
from frontend.utils.api_client import APIClient

st.set_page_config(page_title="Dashboard | Document Intelligence", page_icon="📊", layout="wide")

st.title("📊 Operational Analytics & Performance Dashboard")
st.caption("Live monitoring of document throughput, extraction quality, and model fallback frequency.")

metrics = APIClient.get_dashboard_metrics()

# Top KPI Row
c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    st.metric("Total Documents", metrics.get("total_documents", 0))
with c2:
    st.metric("Completed", metrics.get("completed_documents", 0))
with c3:
    st.metric("Pending Review", metrics.get("pending_reviews", 0))
with c4:
    lat = metrics.get("average_processing_time_sec", 0.0)
    st.metric("Avg Latency", f"{lat:.2f} s")
with c5:
    cost = metrics.get("average_cost_per_page_usd", 0.0)
    st.metric("Cost / Page", f"${cost:.4f}")
with c6:
    fb_rate = metrics.get("fallback_rate", 0.0) * 100
    st.metric("Fallback Rate", f"{fb_rate:.1f}%")

st.divider()

# Charts Row
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("📁 Documents by Category")
    by_type = metrics.get("documents_by_type", {})
    if by_type:
        df_type = pd.DataFrame(list(by_type.items()), columns=["Category", "Count"])
        fig_type = px.bar(
            df_type,
            x="Category",
            y="Count",
            color="Category",
            text="Count",
            color_discrete_sequence=px.colors.qualitative.Prism,
        )
        fig_type.update_layout(showlegend=False, height=350)
        st.plotly_chart(fig_type, use_container_width=True)
    else:
        st.info("No categorized documents yet. Upload documents to generate analytics.")

with col_right:
    st.subheader("⚙️ Processing Status Distribution")
    by_status = metrics.get("documents_by_status", {})
    if by_status:
        df_status = pd.DataFrame(list(by_status.items()), columns=["Status", "Count"])
        fig_status = px.pie(
            df_status,
            names="Status",
            values="Count",
            hole=0.45,
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        fig_status.update_layout(height=350)
        st.plotly_chart(fig_status, use_container_width=True)
    else:
        st.info("No status records available yet.")

st.divider()

st.subheader("📋 System Target Performance Benchmarks")
st.markdown(
    """
| Benchmark Objective | System Target | Current Architecture Design |
|---|---|---|
| **Processing Latency (p95)** | **< 1.50 s / page** | High-throughput asynchronous pipeline with fast OpenCV CLAHE + PyMuPDF rasterization |
| **Field-Level F1 Score** | **> 0.90** | Schema-constrained decoding with multi-factor cross-field validation |
| **Cost Per Page** | **< $0.005** | Tiered lightweight model routing with selective fallback escalation |
| **Automation Rate** | **> 85%** | High-confidence acceptance policy with arithmetic consistency enforcement |
"""
)
