from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models.db_models import (
    ReviewTask,
    ReviewHistory,
    ExtractionRun,
    Document,
    AuditLog,
)
from backend.app.schemas.review import ReviewTaskOut, SubmitCorrectionPayload
from backend.app.utils.logging import logger

router = APIRouter(prefix="/reviews", tags=["Human Review"])


@router.get("/pending", response_model=List[ReviewTaskOut])
def get_pending_reviews(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> List[ReviewTaskOut]:
    """Retrieve all review tasks awaiting human verification."""
    tasks = (
        db.query(ReviewTask)
        .filter(ReviewTask.review_status.in_(["pending", "in_review"]))
        .order_by(ReviewTask.opened_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    results: List[ReviewTaskOut] = []
    for t in tasks:
        doc = db.query(Document).filter(Document.id == t.document_id).first()
        run = db.query(ExtractionRun).filter(ExtractionRun.id == t.extraction_run_id).first()

        results.append(
            ReviewTaskOut(
                id=t.id,
                document_id=t.document_id,
                extraction_run_id=t.extraction_run_id,
                review_status=t.review_status,
                priority=t.priority,
                assigned_to=t.assigned_to,
                review_notes=t.review_notes,
                opened_at=t.opened_at,
                resolved_at=t.resolved_at,
                document_filename=doc.original_filename if doc else None,
                predicted_type=doc.predicted_type if doc else None,
                overall_confidence=run.overall_confidence if run else 0.0,
                structured_json=run.structured_json if run else {},
                history=[h for h in t.history],
            )
        )
    return results


@router.get("/{review_id}", response_model=ReviewTaskOut)
def get_review_task_detail(review_id: str, db: Session = Depends(get_db)) -> ReviewTaskOut:
    """Retrieve complete task details, extracted JSON, and history for a review item."""
    task = db.query(ReviewTask).filter(ReviewTask.id == review_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Review task not found.")

    doc = db.query(Document).filter(Document.id == task.document_id).first()
    run = db.query(ExtractionRun).filter(ExtractionRun.id == task.extraction_run_id).first()

    return ReviewTaskOut(
        id=task.id,
        document_id=task.document_id,
        extraction_run_id=task.extraction_run_id,
        review_status=task.review_status,
        priority=task.priority,
        assigned_to=task.assigned_to,
        review_notes=task.review_notes,
        opened_at=task.opened_at,
        resolved_at=task.resolved_at,
        document_filename=doc.original_filename if doc else None,
        predicted_type=doc.predicted_type if doc else None,
        overall_confidence=run.overall_confidence if run else 0.0,
        structured_json=run.structured_json if run else {},
        history=[h for h in task.history],
    )


@router.put("/{review_id}/corrections", response_model=ReviewTaskOut)
def update_review_fields(
    review_id: str,
    payload: SubmitCorrectionPayload,
    db: Session = Depends(get_db),
) -> ReviewTaskOut:
    """Submit human corrections to extracted fields, recording an immutable audit trail."""
    task = db.query(ReviewTask).filter(ReviewTask.id == review_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Review task not found.")

    run = db.query(ExtractionRun).filter(ExtractionRun.id == task.extraction_run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Extraction run not found.")

    updated_json = dict(run.structured_json)

    for item in payload.corrections:
        orig_val = updated_json.get(item.field_name)
        new_val = item.corrected_value

        # Record history audit entry
        hist = ReviewHistory(
            review_task_id=task.id,
            field_name=item.field_name,
            original_value=str(orig_val) if orig_val is not None else None,
            corrected_value=str(new_val) if new_val is not None else None,
            reviewer_id=payload.reviewer_id,
            timestamp=datetime.now(timezone.utc),
        )
        db.add(hist)
        updated_json[item.field_name] = new_val

    run.structured_json = updated_json
    task.review_status = "in_review"
    if payload.notes:
        task.review_notes = payload.notes
    db.commit()

    logger.info(f"Updated {len(payload.corrections)} field(s) for review task {review_id}")
    return get_review_task_detail(review_id, db)


@router.post("/{review_id}/approve", response_model=ReviewTaskOut)
def approve_review_task(
    review_id: str,
    reviewer_id: str = "operator",
    db: Session = Depends(get_db),
) -> ReviewTaskOut:
    """Approve extraction results, transitioning document status to completed."""
    task = db.query(ReviewTask).filter(ReviewTask.id == review_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Review task not found.")

    task.review_status = "approved"
    task.resolved_at = datetime.now(timezone.utc)
    task.assigned_to = reviewer_id

    doc = db.query(Document).filter(Document.id == task.document_id).first()
    if doc:
        doc.processing_status = "completed"

    audit = AuditLog(
        document_id=task.document_id,
        action_type="review_approve",
        details_json={"reviewer_id": reviewer_id, "review_task_id": review_id},
    )
    db.add(audit)
    db.commit()

    logger.info(f"Approved review task {review_id} by {reviewer_id}")
    return get_review_task_detail(review_id, db)


@router.post("/{review_id}/reject", response_model=ReviewTaskOut)
def reject_review_task(
    review_id: str,
    reason: str = "Rejected by reviewer",
    reviewer_id: str = "operator",
    db: Session = Depends(get_db),
) -> ReviewTaskOut:
    """Reject extraction results, marking document status as failed."""
    task = db.query(ReviewTask).filter(ReviewTask.id == review_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Review task not found.")

    task.review_status = "rejected"
    task.resolved_at = datetime.now(timezone.utc)
    task.review_notes = reason
    task.assigned_to = reviewer_id

    doc = db.query(Document).filter(Document.id == task.document_id).first()
    if doc:
        doc.processing_status = "failed"
        doc.error_message = f"Rejected in review: {reason}"

    audit = AuditLog(
        document_id=task.document_id,
        action_type="review_reject",
        details_json={"reviewer_id": reviewer_id, "reason": reason},
    )
    db.add(audit)
    db.commit()

    logger.info(f"Rejected review task {review_id} by {reviewer_id}")
    return get_review_task_detail(review_id, db)
