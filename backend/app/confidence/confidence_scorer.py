from typing import Dict, Any, List, Tuple
from backend.app.models.base_extractor import FieldEvidence


class ConfidenceScorer:
    """
    Evaluates multi-factor confidence for extracted fields and overall documents.
    Combines OCR evidence presence, schema compliance, cross-field arithmetic, and model certainty.
    """

    WEIGHT_OCR = 0.30
    WEIGHT_SCHEMA = 0.25
    WEIGHT_MATH = 0.25
    WEIGHT_MODEL = 0.20

    @classmethod
    def evaluate_invoice(
        cls, data: Dict[str, Any], field_evidences: List[FieldEvidence]
    ) -> Tuple[float, List[FieldEvidence], List[str]]:
        """
        Evaluate confidence for invoice fields, enforcing arithmetic cross-checks.
        Returns (overall_confidence, calibrated_evidences, anomalies).
        """
        anomalies: List[str] = []
        math_valid = True

        subtotal = float(data.get("subtotal") or 0.0)
        tax = float(data.get("tax_amount") or 0.0)
        discount = float(data.get("discount") or 0.0)
        total = float(data.get("total_amount") or 0.0)

        # 1. Check Grand Total Arithmetic: Subtotal + Tax - Discount == Total
        expected_total = round(subtotal + tax - discount, 2)
        actual_total = round(total, 2)

        if abs(expected_total - actual_total) > 1.0:
            math_valid = False
            anomalies.append(
                f"Arithmetic discrepancy: Subtotal ({subtotal}) + Tax ({tax}) - Discount ({discount}) = "
                f"{expected_total}, but Total Amount stated is {actual_total}."
            )

        # 2. Check Line Items Sum vs Subtotal
        line_items = data.get("line_items", [])
        if line_items:
            items_sum = sum([float(i.get("line_total") or 0.0) for i in line_items])
            if abs(round(items_sum, 2) - round(subtotal, 2)) > 2.0:
                math_valid = False
                anomalies.append(
                    f"Line items sum ({items_sum:.2f}) does not match invoice subtotal ({subtotal:.2f})."
                )

        # Calibrate field evidences
        calibrated_evidences: List[FieldEvidence] = []
        scores: List[float] = []

        for ev in field_evidences:
            s_model = ev.confidence
            s_ocr = 0.95 if ev.bounding_box else 0.70
            s_schema = 1.0 if ev.is_validated else 0.50
            s_math = 1.0 if math_valid else 0.40

            # Compute combined score
            calibrated = (
                cls.WEIGHT_OCR * s_ocr
                + cls.WEIGHT_SCHEMA * s_schema
                + cls.WEIGHT_MATH * s_math
                + cls.WEIGHT_MODEL * s_model
            )
            calibrated = round(min(1.0, max(0.1, calibrated)), 4)

            ev.confidence = calibrated
            if calibrated < 0.70:
                ev.requires_review = True

            calibrated_evidences.append(ev)
            scores.append(calibrated)

        overall = round(sum(scores) / len(scores), 4) if scores else 0.50
        return overall, calibrated_evidences, anomalies

    @classmethod
    def evaluate_contract(
        cls, data: Dict[str, Any], field_evidences: List[FieldEvidence]
    ) -> Tuple[float, List[FieldEvidence], List[str]]:
        """Evaluate confidence for contract extractions."""
        anomalies: List[str] = []
        if not data.get("contract_title"):
            anomalies.append("Missing mandatory contract title.")
        if not data.get("parties") or len(data.get("parties", [])) < 2:
            anomalies.append("Contract specifies fewer than two identifiable parties.")

        scores: List[float] = []
        for ev in field_evidences:
            if anomalies:
                ev.confidence = round(ev.confidence * 0.85, 4)
            scores.append(ev.confidence)

        overall = round(sum(scores) / len(scores), 4) if scores else 0.75
        return overall, field_evidences, anomalies

    @classmethod
    def evaluate_form(
        cls, data: Dict[str, Any], field_evidences: List[FieldEvidence]
    ) -> Tuple[float, List[FieldEvidence], List[str]]:
        """Evaluate confidence for business forms."""
        anomalies: List[str] = []
        if not data.get("applicant_name"):
            anomalies.append("Applicant name is missing from form extraction.")
        if not data.get("signature_present"):
            anomalies.append("Authorized signature not identified.")

        scores: List[float] = []
        for ev in field_evidences:
            scores.append(ev.confidence)

        overall = round(sum(scores) / len(scores), 4) if scores else 0.70
        return overall, field_evidences, anomalies
