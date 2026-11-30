import sys
from pathlib import Path

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import streamlit as st
import threading
import time
from frontend.utils.api_client import APIClient


@st.cache_resource
def ensure_backend_active():
    """Ensure FastAPI backend is running; starts embedded background server if offline."""
    status = APIClient.check_health()
    if status.get("status") != "healthy":
        import uvicorn
        from backend.app.main import app as fastapi_app

        def _run_bg():
            try:
                uvicorn.run(fastapi_app, host="127.0.0.1", port=8000, log_level="warning")
            except Exception:
                pass

        bg_thread = threading.Thread(target=_run_bg, daemon=True)
        bg_thread.start()
        time.sleep(2)
        return APIClient.check_health()
    return status

st.set_page_config(
    page_title="Enterprise Document Intelligence",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Styling
st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #4B5563;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 1.2rem;
        text-align: center;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Sidebar System Status
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/document.png", width=64)
    st.title("Document AI")
    st.caption("Multimodal Enterprise Processing")

    health = ensure_backend_active()
    if health.get("status") == "healthy":
        st.success("● Backend API: Online")
    else:
        st.error("● Backend API: Offline")

    st.divider()
    st.markdown("**Core Modules:**")
    st.markdown("- 📥 Ingestion & Preprocessing")
    st.markdown("- 🔍 OCR & Layout Analysis")
    st.markdown("- 🧠 Multimodal VLM Extraction")
    st.markdown("- ⚖️ Confidence & Fallback")
    st.markdown("- ✍️ Human-in-the-Loop Review")
    st.markdown("- 📁 Export (JSON/CSV/Excel)")

# Main Landing Page
st.markdown('<div class="main-header">📄 Enterprise Document Intelligence Platform</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">AI-Powered Intelligent Document Processing, Model Routing & Structured Data Extraction</div>',
    unsafe_allow_html=True,
)

metrics = APIClient.get_dashboard_metrics()

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Documents", metrics.get("total_documents", 0))
with col2:
    st.metric("Processed", metrics.get("completed_documents", 0))
with col3:
    st.metric("Pending Review", metrics.get("pending_reviews", 0))
with col4:
    avg_lat = metrics.get("average_processing_time_sec", 0.0)
    st.metric("Avg Latency", f"{avg_lat:.2f} s")

st.divider()

st.subheader("⚡ Quick Navigation")
nav1, nav2, nav3, nav4 = st.columns(4)
with nav1:
    st.info("📊 **Dashboard**\n\nMonitor processing volume, category distribution, and latency statistics.")
with nav2:
    st.info("📤 **Upload Documents**\n\nIngest PDFs, PNGs, and TIFFs with automated deskewing and contrast optimization.")
with nav3:
    st.info("🔍 **Processing & Results**\n\nInspect visual bounding boxes and extracted structured JSON schemas.")
with nav4:
    st.info("✍️ **Human Review**\n\nVerify and correct low-confidence extractions with immutable audit history.")
