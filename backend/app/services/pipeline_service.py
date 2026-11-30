import time
from pathlib import Path
from typing import List, Optional
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.models.db_models import (
    Document,
    DocumentPage,
    PageOCRData,
    ExtractionRun,
    ExtractedField,
    ReviewTask,
    AuditLog,
)
from backend.app.ocr.ocr_factory import get_ocr_engine
from backend.app.classification.classifier import DocumentClassifier
from backend.app.models.extractor_factory import get_document_extractor
from backend.app.confidence.confidence_scorer import ConfidenceScorer
from backend.app.fallback.fallback_orchestrator import FallbackOrchestrator
from backend.app.fallback.routing_engine import RoutingDecision
from backend.app.stitching.page_aggregator import PageAggregator
from backend.app.utils.logging import logger


class PipelineService:
    """Coordinates end-to-end processing: Preprocess -> OCR -> Classify -> Extract -> Score -> Route -> Review."""

    @classmethod
    def execute_pipeline(cls, document_id: str, db: Session) -> ExtractionRun:
        """Run the complete extraction, scoring, and routing pipeline on an uploaded document."""
        start_time = time.time()
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise ValueError(f"Document with ID {document_id} not found.")

        pages = (
            db.query(DocumentPage)
            .filter(DocumentPage.document_id == document_id)
            .order_by(DocumentPage.page_number.asc())
            .all()
        )
        if not pages:
            raise ValueError(f"No pages found for document {document_id}.")

        doc.processing_status = "processing"
        db.commit()

        # Step 1: Run OCR on all pages
        ocr_engine = get_ocr_engine()
        ocr_results = []
        combined_text = []

        for p in pages:
            target_img = Path(p.processed_image_path or p.raw_image_path)
            # If original file was PDF and has text, native PDF extraction is superior
            orig_path = Path(doc.file_path)
            if orig_path.suffix.lower() == ".pdf":
                res = ocr_engine.extract_from_pdf_page(orig_path, p.page_number)
            else:
                res = ocr_engine.extract_from_image(target_img)

            ocr_results.append(res)
            combined_text.append(res.raw_text)

            # Persist PageOCRData
            ocr_record = (
                db.query(PageOCRData).filter(PageOCRData.page_id == p.id).first()
            )
            if not ocr_record:
                ocr_record = PageOCRData(
                    page_id=p.id,
                    raw_text=res.raw_text,
                    tokens_and_boxes=[t.model_dump() for t in res.tokens],
                    average_ocr_confidence=res.average_confidence,
                    ocr_engine=res.engine,
                )
                db.add(ocr_record)
            else:
                ocr_record.raw_text = res.raw_text
                ocr_record.tokens_and_boxes = [t.model_dump() for t in res.tokens]
                ocr_record.average_ocr_confidence = res.average_confidence
                ocr_record.ocr_engine = res.engine

        db.commit()
        full_doc_text = "\n\n".join(combined_text)

        # Step 2: Classify Document Category
        classification = DocumentClassifier.classify_text(full_doc_text)
        doc.predicted_type = classification.predicted_type
        doc.classification_confidence = classification.confidence
        db.commit()

        logger.info(
            f"Document {document_id} classified as '{doc.predicted_type}' "
            f"(confidence={doc.classification_confidence:.4f})"
        )

        # Step 3: Extract Structured Fields using Model Backend
        extractor = get_document_extractor(settings.DEFAULT_MODEL_BACKEND)
        page_image_paths = [Path(p.processed_image_path or p.raw_image_path) for p in pages]

        primary_result = extractor.extract(
            document_id=doc.id,
            document_type=doc.predicted_type,
            page_image_paths=page_image_paths,
            ocr_results=ocr_results,
        )

        # Step 4: Multi-Page Stitching (if Invoice)
        if doc.predicted_type == "invoice" and len(pages) > 1:
            aggregated_data, stitched_evidences = PageAggregator.aggregate_multi_page_invoice(
                [primary_result.extracted_data], primary_result.field_evidences
            )
            primary_result.extracted_data = aggregated_data
            primary_result.field_evidences = stitched_evidences

        # Step 5: Multi-Factor Confidence Scoring
        if doc.predicted_type == "invoice":
            conf, evidences, anomalies = ConfidenceScorer.evaluate_invoice(
                primary_result.extracted_data, primary_result.field_evidences
            )
        elif doc.predicted_type == "contract":
            conf, evidences, anomalies = ConfidenceScorer.evaluate_contract(
                primary_result.extracted_data, primary_result.field_evidences
            )
        else:
            conf, evidences, anomalies = ConfidenceScorer.evaluate_form(
                primary_result.extracted_data, primary_result.field_evidences
            )

        primary_result.field_evidences = evidences

        # Step 6: Intelligent Model Routing & Fallback Execution
        final_result, routing_decision, final_conf, final_anomalies = FallbackOrchestrator.execute_with_fallback(
            document_id=doc.id,
            document_type=doc.predicted_type,
            page_image_paths=page_image_paths,
            ocr_results=ocr_results,
            primary_result=primary_result,
            primary_confidence=conf,
            primary_anomalies=anomalies,
        )

        total_latency = round(time.time() - start_time, 4)

        # Step 7: Persist ExtractionRun and Field Records
        extraction_run = ExtractionRun(
            document_id=doc.id,
            model_backend=final_result.model_backend,
            model_version=final_result.model_version,
            overall_confidence=final_conf,
            routing_decision=routing_decision.value,
            latency_seconds=total_latency,
            estimated_cost_usd=final_result.estimated_cost_usd,
            structured_json=final_result.extracted_data,
            validation_status=final_result.validation_status,
            validation_errors=final_anomalies,
        )
        db.add(extraction_run)
        db.commit()
        db.refresh(extraction_run)

        # Store ExtractedFields
        for ev in final_result.field_evidences:
            fld = ExtractedField(
                extraction_run_id=extraction_run.id,
                field_name=ev.field_name,
                field_path=ev.field_path,
                predicted_value=str(ev.predicted_value) if ev.predicted_value is not None else None,
                confidence_score=ev.confidence,
                page_number=ev.page_number,
                bounding_box=ev.bounding_box,
                is_validated=ev.is_validated,
                requires_review=ev.requires_review,
            )
            db.add(fld)

        # Step 8: Update Document Status & Trigger Review Task if needed
        if routing_decision == RoutingDecision.HUMAN_REVIEW:
            doc.processing_status = "review_needed"
            review_task = ReviewTask(
                document_id=doc.id,
                extraction_run_id=extraction_run.id,
                review_status="pending",
                priority="high" if final_conf < 0.50 else "normal",
                review_notes=f"Anomalies: {'; '.join(final_anomalies)}" if final_anomalies else "Low confidence score",
            )
            db.add(review_task)
        else:
            doc.processing_status = "completed"

        # Record Audit Log
        audit = AuditLog(
            document_id=doc.id,
            action_type="extract",
            details_json={
                "routing_decision": routing_decision.value,
                "confidence": final_conf,
                "latency_sec": total_latency,
                "anomalies_count": len(final_anomalies),
            },
        )
        db.add(audit)
        db.commit()
        db.refresh(extraction_run)

        logger.info(
            f"Pipeline completed for document {doc.id}: "
            f"decision={routing_decision.value}, conf={final_conf:.4f}, latency={total_latency:.2f}s"
        )
        return extraction_run
