from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.database import get_db
from backend.app.models.db_models import Document, ExtractionRun, ReviewTask

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard")
def get_dashboard_metrics(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Calculate and return operational KPI statistics for dashboard display."""
    total_docs = db.query(Document).count()
    completed_docs = db.query(Document).filter(Document.processing_status == "completed").count()
    pending_reviews = db.query(ReviewTask).filter(ReviewTask.review_status.in_(["pending", "in_review"])).count()
    failed_docs = db.query(Document).filter(Document.processing_status == "failed").count()

    # Latency and cost metrics across extraction runs
    runs = db.query(ExtractionRun).all()
    total_runs = len(runs)
    avg_latency = (
        round(sum([r.latency_seconds for r in runs]) / total_runs, 3) if total_runs > 0 else 0.0
    )
    avg_cost = (
        round(sum([r.estimated_cost_usd for r in runs]) / total_runs, 4) if total_runs > 0 else 0.0
    )

    # Fallback and review rates
    fallback_count = sum([1 for r in runs if "fallback" in (r.routing_decision or "")])
    fallback_rate = round(fallback_count / total_runs, 4) if total_runs > 0 else 0.0
    human_review_rate = round(pending_reviews / total_docs, 4) if total_docs > 0 else 0.0
    success_rate = round(completed_docs / total_docs, 4) if total_docs > 0 else 1.0

    # Group counts
    by_type = dict(
        db.query(Document.predicted_type, func.count(Document.id))
        .group_by(Document.predicted_type)
        .all()
    )
    by_status = dict(
        db.query(Document.processing_status, func.count(Document.id))
        .group_by(Document.processing_status)
        .all()
    )

    return {
        "total_documents": total_docs,
        "completed_documents": completed_docs,
        "pending_reviews": pending_reviews,
        "failed_documents": failed_docs,
        "average_processing_time_sec": avg_latency,
        "average_cost_per_page_usd": avg_cost,
        "extraction_success_rate": success_rate,
        "fallback_rate": fallback_rate,
        "human_review_rate": human_review_rate,
        "documents_by_type": by_type,
        "documents_by_status": by_status,
    }
