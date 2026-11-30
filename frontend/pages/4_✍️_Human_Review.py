import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import streamlit as st
import pandas as pd
from frontend.utils.api_client import APIClient

st.set_page_config(page_title="Human Review | Document Intelligence", page_icon="✍️", layout="wide")

st.title("✍️ Human-in-the-Loop Review Queue")
st.caption("Inspect and verify documents flagged by confidence routing or validation anomalies before final approval.")

pending_tasks = APIClient.get_pending_reviews()

if not pending_tasks:
    st.success("🎉 All caught up! There are currently no pending review tasks in the queue.")
    st.stop()

st.write(f"**{len(pending_tasks)} document(s) awaiting verification.**")

# Select Task
task_options = {
    f"{t.get('document_filename', 'Doc')} ({t['id'][:8]}...) - Priority: {t['priority'].upper()}": t["id"]
    for t in pending_tasks
}
selected_label = st.selectbox("Select document to review:", list(task_options.keys()))
selected_task_id = task_options[selected_label]

task = APIClient.get_review_detail(selected_task_id)
doc_id = task["document_id"]
doc = APIClient.get_document_details(doc_id)
structured = task.get("structured_json", {})

col_info1, col_info2, col_info3 = st.columns(3)
with col_info1:
    st.markdown(f"**Document:** `{task.get('document_filename')}`")
with col_info2:
    st.markdown(f"**Priority:** :{ 'red' if task['priority']=='high' else 'orange' }[{task['priority'].upper()}]")
with col_info3:
    st.markdown(f"**AI Confidence:** `{task.get('overall_confidence', 0.0)*100:.1f}%`")

if task.get("review_notes"):
    st.warning(f"⚠️ **Flagged Reason:** {task['review_notes']}")

st.divider()

# Side-by-Side Review Workspace
col_img, col_form = st.columns([1, 1])

with col_img:
    st.subheader("🖼️ Original Document Image")
    pages = doc.get("pages", [])
    if pages:
        p_num = st.selectbox("Page:", [p["page_number"] for p in pages], key="rev_page_sel")
        img_url = APIClient.get_page_image_url(doc_id, p_num, processed=True)
        st.image(img_url, caption=f"Page {p_num}", use_container_width=True)

with col_form:
    st.subheader("📝 Field Verification & Editing")
    st.caption("Modify any uncertain values below. Corrections are recorded in the immutable audit log.")

    reviewer_name = st.text_input("Reviewer ID / Signature:", value="analyst_operator")

    # Form with editable text inputs for top-level scalar fields
    modified_fields = {}
    with st.form("review_edit_form"):
        for k, v in structured.items():
            if k not in ["line_items", "document_type", "checkbox_selections", "identification_fields"]:
                modified_fields[k] = st.text_input(f"{k.replace('_', ' ').title()}:", value=str(v if v is not None else ""))

        submitted_changes = st.form_submit_button("💾 Save Field Corrections")
        if submitted_changes:
            corrections = []
            for k, val in modified_fields.items():
                orig_str = str(structured.get(k, ""))
                if val != orig_str:
                    # Attempt numeric cast if applicable
                    new_val = val
                    try:
                        if "." in val:
                            new_val = float(val)
                        elif val.isdigit():
                            new_val = int(val)
                    except ValueError:
                        pass
                    corrections.append({"field_name": k, "corrected_value": new_val})

            if corrections:
                APIClient.submit_corrections(selected_task_id, corrections, reviewer_name)
                st.success(f"Successfully saved {len(corrections)} correction(s)!")
                st.rerun()
            else:
                st.info("No field values were modified.")

    # Approval and Rejection Actions
    st.divider()
    act1, act2 = st.columns(2)
    with act1:
        if st.button("✅ Approve Extraction", type="primary", use_container_width=True):
            APIClient.approve_review(selected_task_id, reviewer_name)
            st.success("Document approved and completed!")
            st.rerun()
    with act2:
        reject_reason = st.text_input("Rejection Reason:", value="Unreadable / corrupted document")
        if st.button("❌ Reject Document", use_container_width=True):
            APIClient.reject_review(selected_task_id, reject_reason, reviewer_name)
            st.error("Document rejected.")
            st.rerun()

st.divider()
st.subheader("📜 Modification Audit History")
hist = task.get("history", [])
if hist:
    df_hist = pd.DataFrame(hist)
    st.dataframe(df_hist[["field_name", "original_value", "corrected_value", "reviewer_id", "timestamp"]], use_container_width=True)
else:
    st.info("No manual corrections made yet.")
