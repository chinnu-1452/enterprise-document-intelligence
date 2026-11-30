import os
import threading
import time
from typing import Any, Dict, List, Optional
import requests

API_BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000/api/v1")
_embedded_started = False


def start_embedded_backend_if_needed():
    """Start embedded background FastAPI server if running in single-process mode (e.g. Streamlit Cloud)."""
    global _embedded_started
    if not _embedded_started:
        _embedded_started = True
        try:
            import uvicorn
            from backend.app.main import app as fastapi_app

            def _serve():
                try:
                    uvicorn.run(fastapi_app, host="127.0.0.1", port=8000, log_level="warning")
                except Exception:
                    pass

            t = threading.Thread(target=_serve, daemon=True)
            t.start()
            time.sleep(2)
        except Exception:
            pass


class APIClient:
    """Helper client for Streamlit UI to interact with FastAPI backend."""

    @staticmethod
    def check_health() -> Dict[str, Any]:
        """Check backend health and connectivity."""
        try:
            resp = requests.get(f"{API_BASE_URL}/health", timeout=3)
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            # If backend is offline and target is localhost, attempt embedded start
            if "127.0.0.1" in API_BASE_URL or "localhost" in API_BASE_URL:
                start_embedded_backend_if_needed()
                try:
                    resp = requests.get(f"{API_BASE_URL}/health", timeout=3)
                    if resp.status_code == 200:
                        return resp.json()
                except Exception:
                    pass
        return {"status": "offline", "database_connected": False}

    @staticmethod
    def get_dashboard_metrics() -> Dict[str, Any]:
        """Fetch dashboard analytics KPIs."""
        try:
            resp = requests.get(f"{API_BASE_URL}/analytics/dashboard", timeout=5)
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
        return {}

    @staticmethod
    def upload_document(file_name: str, file_bytes: bytes, mime_type: str) -> Dict[str, Any]:
        """Upload a file to the backend."""
        files = {"file": (file_name, file_bytes, mime_type)}
        resp = requests.post(f"{API_BASE_URL}/documents/upload", files=files, timeout=120)
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def list_documents(doc_type: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """List documents with optional filtering."""
        params = {}
        if doc_type and doc_type != "All":
            params["doc_type"] = doc_type.lower()
        if status and status != "All":
            params["status"] = status.lower()

        try:
            resp = requests.get(f"{API_BASE_URL}/documents", params=params, timeout=10)
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
        return []

    @staticmethod
    def get_document_details(document_id: str) -> Dict[str, Any]:
        """Fetch single document metadata."""
        resp = requests.get(f"{API_BASE_URL}/documents/{document_id}", timeout=10)
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def process_document(document_id: str) -> Dict[str, Any]:
        """Trigger AI processing on a document."""
        resp = requests.post(f"{API_BASE_URL}/documents/{document_id}/process", timeout=120)
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def get_document_results(document_id: str) -> Dict[str, Any]:
        """Fetch extraction results and fields for a document."""
        resp = requests.get(f"{API_BASE_URL}/documents/{document_id}/results", timeout=10)
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def get_page_image_url(document_id: str, page_number: int, processed: bool = True) -> str:
        """Construct direct URL to fetch rendered page image."""
        return f"{API_BASE_URL}/documents/{document_id}/page-image/{page_number}?processed={str(processed).lower()}"

    @staticmethod
    def get_pending_reviews() -> List[Dict[str, Any]]:
        """Fetch list of pending human reviews."""
        try:
            resp = requests.get(f"{API_BASE_URL}/reviews/pending", timeout=10)
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
        return []

    @staticmethod
    def get_review_detail(review_id: str) -> Dict[str, Any]:
        """Fetch detail of a specific review task."""
        resp = requests.get(f"{API_BASE_URL}/reviews/{review_id}", timeout=10)
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def submit_corrections(review_id: str, corrections: List[Dict[str, Any]], reviewer_id: str) -> Dict[str, Any]:
        """Submit field updates for a review task."""
        payload = {"corrections": corrections, "reviewer_id": reviewer_id}
        resp = requests.put(f"{API_BASE_URL}/reviews/{review_id}/corrections", json=payload, timeout=10)
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def approve_review(review_id: str, reviewer_id: str) -> Dict[str, Any]:
        """Approve review task."""
        resp = requests.post(f"{API_BASE_URL}/reviews/{review_id}/approve?reviewer_id={reviewer_id}", timeout=10)
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def reject_review(review_id: str, reason: str, reviewer_id: str) -> Dict[str, Any]:
        """Reject review task."""
        params = {"reason": reason, "reviewer_id": reviewer_id}
        resp = requests.post(f"{API_BASE_URL}/reviews/{review_id}/reject", params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def get_export_url(document_id: str, format_type: str) -> str:
        """Construct export file download URL."""
        return f"{API_BASE_URL}/documents/{document_id}/export?format={format_type.lower()}"
