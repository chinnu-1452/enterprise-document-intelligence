from pathlib import Path
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, UploadFile, File, Query, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.common import DocumentOut, DocumentUploadResponse
from backend.app.services.document_service import DocumentService
from backend.app.services.pipeline_service import PipelineService
from backend.app.models.db_models import DocumentPage, ExtractionRun, ExtractedField

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> DocumentUploadResponse:
    """
    Upload a document (PDF, PNG, JPG, TIFF).
    Validates file integrity, renders page images, and applies preprocessing.
    """
    doc = await DocumentService.ingest_upload(file, db)
    return DocumentUploadResponse(
        message="Document uploaded and preprocessed successfully.",
        document=DocumentOut.model_validate(doc),
    )


@router.get("", response_model=List[DocumentOut])
def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    doc_type: Optional[str] = Query(None, description="Filter by document type (invoice, contract, form)"),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db),
) -> List[DocumentOut]:
    """List documents with pagination and optional filtering."""
    docs, _ = DocumentService.list_documents(db, skip=skip, limit=limit, doc_type=doc_type, status=status)
    return [DocumentOut.model_validate(d) for d in docs]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document_by_id(document_id: str, db: Session = Depends(get_db)) -> DocumentOut:
    """Retrieve details, status, and pages of a specific document."""
    doc = DocumentService.get_document(document_id, db)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return DocumentOut.model_validate(doc)


@router.get("/{document_id}/page-image/{page_number}")
def get_page_image(
    document_id: str,
    page_number: int,
    processed: bool = Query(True, description="Return preprocessed image if True, else raw image"),
    db: Session = Depends(get_db),
):
    """Serve the rendered image of a document page for UI display."""
    page = (
        db.query(DocumentPage)
        .filter(DocumentPage.document_id == document_id, DocumentPage.page_number == page_number)
        .first()
    )
    if not page:
        raise HTTPException(status_code=404, detail="Page not found.")

    target_path = Path(page.processed_image_path if processed and page.processed_image_path else page.raw_image_path)
    if not target_path.exists():
        raise HTTPException(status_code=404, detail="Image file does not exist on disk.")

    return FileResponse(target_path, media_type="image/png")


@router.post("/{document_id}/process")
def process_document(document_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Execute end-to-end OCR, classification, extraction, scoring, and routing on a document."""
    doc = DocumentService.get_document(document_id, db)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    try:
        run = PipelineService.execute_pipeline(document_id, db)
        return {
            "message": "Processing executed successfully.",
            "document_id": document_id,
            "extraction_run_id": run.id,
            "predicted_type": doc.predicted_type,
            "routing_decision": run.routing_decision,
            "overall_confidence": run.overall_confidence,
            "latency_seconds": run.latency_seconds,
            "structured_json": run.structured_json,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline processing failed: {str(e)}")


@router.get("/{document_id}/results")
def get_document_results(document_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Retrieve all structured extraction runs and field predictions for a document."""
    doc = DocumentService.get_document(document_id, db)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    runs = (
        db.query(ExtractionRun)
        .filter(ExtractionRun.document_id == document_id)
        .order_by(ExtractionRun.executed_at.desc())
        .all()
    )

    result_payloads = []
    for r in runs:
        fields = (
            db.query(ExtractedField)
            .filter(ExtractedField.extraction_run_id == r.id)
            .all()
        )
        result_payloads.append({
            "extraction_id": r.id,
            "model_backend": r.model_backend,
            "overall_confidence": r.overall_confidence,
            "routing_decision": r.routing_decision,
            "latency_seconds": r.latency_seconds,
            "validation_status": r.validation_status,
            "structured_json": r.structured_json,
            "fields": [
                {
                    "field_name": f.field_name,
                    "predicted_value": f.predicted_value,
                    "confidence_score": f.confidence_score,
                    "page_number": f.page_number,
                    "bounding_box": f.bounding_box,
                    "requires_review": f.requires_review,
                }
                for f in fields
            ],
            "executed_at": r.executed_at.isoformat() if r.executed_at else None,
        })

    return {
        "document_id": document_id,
        "filename": doc.original_filename,
        "processing_status": doc.processing_status,
        "predicted_type": doc.predicted_type,
        "classification_confidence": doc.classification_confidence,
        "extraction_runs": result_payloads,
    }


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str, db: Session = Depends(get_db)):
    """Delete a document and all related database records."""
    success = DocumentService.delete_document(document_id, db)
    if not success:
        raise HTTPException(status_code=404, detail="Document not found.")
    return None
