from pathlib import Path
from typing import List, Tuple
from backend.app.config import settings
from backend.app.models.base_extractor import ExtractionResult
from backend.app.models.extractor_factory import get_document_extractor
from backend.app.fallback.routing_engine import RoutingEngine, RoutingDecision
from backend.app.confidence.confidence_scorer import ConfidenceScorer
from backend.app.ocr.base_ocr import OCRResult
from backend.app.utils.logging import logger


class FallbackOrchestrator:
    """Manages secondary model invocation and escalation when initial confidence is insufficient."""

    @classmethod
    def execute_with_fallback(
        cls,
        document_id: str,
        document_type: str,
        page_image_paths: List[Path],
        ocr_results: List[OCRResult],
        primary_result: ExtractionResult,
        primary_confidence: float,
        primary_anomalies: List[str],
    ) -> Tuple[ExtractionResult, RoutingDecision, float, List[str]]:
        """
        Orchestrate routing decision and fallback re-extraction if needed.
        Returns (final_result, routing_decision, final_confidence, final_anomalies).
        """
        initial_route = RoutingEngine.evaluate_route(
            overall_confidence=primary_confidence,
            validation_status=primary_result.validation_status,
            has_anomalies=len(primary_anomalies) > 0,
        )

        if initial_route != RoutingDecision.FALLBACK:
            return primary_result, initial_route, primary_confidence, primary_anomalies

        logger.info(f"Triggering fallback model re-extraction for document {document_id}...")

        # Invoke fallback extractor
        fallback_extractor = get_document_extractor(settings.FALLBACK_MODEL_BACKEND)
        fallback_result = fallback_extractor.extract(
            document_id=document_id,
            document_type=document_type,
            page_image_paths=page_image_paths,
            ocr_results=ocr_results,
        )
        fallback_result.model_backend = f"{fallback_result.model_backend} (fallback_escalation)"

        # Re-score confidence
        if document_type == "invoice":
            conf, evidences, anomalies = ConfidenceScorer.evaluate_invoice(
                fallback_result.extracted_data, fallback_result.field_evidences
            )
        elif document_type == "contract":
            conf, evidences, anomalies = ConfidenceScorer.evaluate_contract(
                fallback_result.extracted_data, fallback_result.field_evidences
            )
        else:
            conf, evidences, anomalies = ConfidenceScorer.evaluate_form(
                fallback_result.extracted_data, fallback_result.field_evidences
            )

        fallback_result.field_evidences = evidences

        # Evaluate if fallback resolved the uncertainty
        if conf >= 0.85 and len(anomalies) == 0 and fallback_result.validation_status == "valid":
            logger.info(f"Fallback model succeeded with confidence {conf:.4f} -> Accepted")
            return fallback_result, RoutingDecision.AUTO_ACCEPT, conf, anomalies
        else:
            logger.warning(
                f"Fallback model could not definitively resolve document {document_id} (conf={conf:.4f}) -> Routing to HUMAN_REVIEW"
            )
            return fallback_result, RoutingDecision.HUMAN_REVIEW, conf, anomalies
