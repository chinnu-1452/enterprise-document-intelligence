from backend.app.confidence.confidence_scorer import ConfidenceScorer
from backend.app.fallback.routing_engine import RoutingEngine, RoutingDecision
from backend.app.models.base_extractor import FieldEvidence, ExtractionResult
from backend.app.fallback.fallback_orchestrator import FallbackOrchestrator


def test_confidence_scorer_arithmetic_valid():
    """Verify mathematically sound invoice achieves high confidence without anomalies."""
    data = {
        "subtotal": 1000.0,
        "tax_amount": 180.0,
        "discount": 0.0,
        "total_amount": 1180.0,
        "line_items": [
            {"description": "Item 1", "quantity": 1.0, "unit_price": 1000.0, "line_total": 1000.0}
        ],
    }
    evidences = [
        FieldEvidence(field_name="total_amount", field_path="total_amount", predicted_value=1180.0, confidence=0.95, bounding_box=[10, 10, 50, 20])
    ]

    conf, evs, anomalies = ConfidenceScorer.evaluate_invoice(data, evidences)
    assert conf >= 0.85
    assert len(anomalies) == 0


def test_confidence_scorer_arithmetic_invalid():
    """Verify arithmetic mismatch lowers confidence score and flags anomalies."""
    data = {
        "subtotal": 1000.0,
        "tax_amount": 180.0,
        "discount": 0.0,
        "total_amount": 2500.0,  # Clearly wrong total
        "line_items": [
            {"description": "Item 1", "quantity": 1.0, "unit_price": 1000.0, "line_total": 1000.0}
        ],
    }
    evidences = [
        FieldEvidence(field_name="total_amount", field_path="total_amount", predicted_value=2500.0, confidence=0.90)
    ]

    conf, evs, anomalies = ConfidenceScorer.evaluate_invoice(data, evidences)
    assert len(anomalies) > 0
    assert "Arithmetic discrepancy" in anomalies[0]
    assert conf < 0.80


def test_routing_engine_boundaries():
    """Verify routing decision boundaries (>=0.90, 0.60-0.89, <0.60)."""
    assert RoutingEngine.evaluate_route(0.95, "valid", False) == RoutingDecision.AUTO_ACCEPT
    assert RoutingEngine.evaluate_route(0.75, "valid", False) == RoutingDecision.FALLBACK
    assert RoutingEngine.evaluate_route(0.50, "valid", False) == RoutingDecision.HUMAN_REVIEW
    # Even high score goes to review if anomalies present or validation failed
    assert RoutingEngine.evaluate_route(0.98, "invalid", False) == RoutingDecision.HUMAN_REVIEW
    assert RoutingEngine.evaluate_route(0.98, "valid", True) == RoutingDecision.HUMAN_REVIEW


def test_fallback_orchestrator_execution(tmp_path):
    """Verify FallbackOrchestrator invokes fallback and determines appropriate routing."""
    mock_result = ExtractionResult(
        document_type="invoice",
        extracted_data={"subtotal": 500.0, "tax_amount": 50.0, "total_amount": 550.0},
        model_backend="mock_vlm",
        validation_status="valid",
    )

    final_res, decision, conf, anomalies = FallbackOrchestrator.execute_with_fallback(
        document_id="doc_fb_1",
        document_type="invoice",
        page_image_paths=[],
        ocr_results=[],
        primary_result=mock_result,
        primary_confidence=0.72,  # Triggers fallback
        primary_anomalies=[],
    )

    assert decision in [RoutingDecision.AUTO_ACCEPT, RoutingDecision.HUMAN_REVIEW]
