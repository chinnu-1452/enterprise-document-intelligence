import re
from typing import Dict, List, Any
from pydantic import BaseModel, Field


class ClassificationResult(BaseModel):
    """Result of document category classification."""
    predicted_type: str = Field(..., description="One of: invoice, contract, form, unknown")
    confidence: float = Field(..., ge=0.0, le=1.0)
    evidence_keywords: List[str] = Field(default_factory=list)
    category_scores: Dict[str, float] = Field(default_factory=dict)


class DocumentClassifier:
    """Classifies business documents based on lexical topology, keywords, and structural patterns."""

    KEYWORDS = {
        "invoice": [
            ("invoice", 3.0),
            ("tax invoice", 5.0),
            ("bill to", 4.0),
            ("gstin", 4.0),
            ("subtotal", 4.0),
            ("total amount", 4.0),
            ("grand total", 4.0),
            ("unit price", 3.0),
            ("line items", 3.0),
            ("due date", 3.0),
            ("payment terms", 2.0),
            ("cgst", 3.0),
            ("sgst", 3.0),
            ("vendor", 2.0),
            ("remit", 2.0),
            ("qty", 2.0),
        ],
        "contract": [
            ("agreement", 4.0),
            ("master services agreement", 6.0),
            ("parties involved", 4.0),
            ("effective date", 4.0),
            ("expiration date", 4.0),
            ("governing law", 5.0),
            ("termination clause", 5.0),
            ("confidentiality", 4.0),
            ("indemnification", 4.0),
            ("obligations", 3.0),
            ("material breach", 4.0),
            ("scope of services", 4.0),
            ("contract value", 3.0),
            ("in witness whereof", 5.0),
        ],
        "form": [
            ("form", 2.5),
            ("application form", 5.0),
            ("applicant", 4.0),
            ("applicant information", 5.0),
            ("registration", 3.0),
            ("application id", 4.0),
            ("submission date", 3.0),
            ("pan number", 4.0),
            ("declaration", 3.0),
            ("signature present", 4.0),
            ("entity type", 3.0),
            ("checkbox", 2.0),
            ("signed by", 3.0),
        ],
    }

    REGEX_PATTERNS = {
        "invoice": [
            r"inv[-\s]?[0-9a-z]+",
            r"gstin\s*[:\s]\s*[0-9a-z]{15}",
            r"subtotal\s*[:\s]",
            r"total\s+amount\s*[:\s]",
        ],
        "contract": [
            r"agr[-\s]?[0-9a-z]+",
            r"section\s+\d+[:\.]",
            r"governing\s+law",
            r"shall\s+be\s+governed",
        ],
        "form": [
            r"app[-\s]?[0-9a-z]+",
            r"application\s+id\s*[:\s]",
            r"\[x\]|\[\s*\]",
            r"pan\s*(?:no|number)?\s*[:\s]",
        ],
    }

    @classmethod
    def classify_text(cls, text: str) -> ClassificationResult:
        """Classify document text into invoice, contract, form, or unknown."""
        if not text or len(text.strip()) < 15:
            return ClassificationResult(
                predicted_type="unknown",
                confidence=0.0,
                evidence_keywords=[],
                category_scores={"invoice": 0.0, "contract": 0.0, "form": 0.0},
            )

        lower_text = text.lower()
        raw_scores: Dict[str, float] = {"invoice": 0.0, "contract": 0.0, "form": 0.0}
        found_evidence: Dict[str, List[str]] = {"invoice": [], "contract": [], "form": []}

        # 1. Keyword matching
        for category, kw_list in cls.KEYWORDS.items():
            for kw, weight in kw_list:
                count = lower_text.count(kw)
                if count > 0:
                    score_gain = weight * min(count, 3)
                    raw_scores[category] += score_gain
                    found_evidence[category].append(kw)

        # 2. Structural Regex matching
        for category, patterns in cls.REGEX_PATTERNS.items():
            for pat in patterns:
                matches = re.findall(pat, lower_text)
                if matches:
                    raw_scores[category] += 3.0 * min(len(matches), 2)
                    found_evidence[category].append(pat)

        # 3. Score Normalization
        total_score = sum(raw_scores.values())
        if total_score == 0:
            return ClassificationResult(
                predicted_type="unknown",
                confidence=0.0,
                evidence_keywords=[],
                category_scores={"invoice": 0.0, "contract": 0.0, "form": 0.0},
            )

        # Softmax-style / proportional confidence
        normalized_scores = {k: round(v / total_score, 4) for k, v in raw_scores.items()}
        best_category = max(raw_scores, key=raw_scores.get)
        best_raw = raw_scores[best_category]

        # Minimum threshold check
        if best_raw < 5.0 or normalized_scores[best_category] < 0.45:
            return ClassificationResult(
                predicted_type="unknown",
                confidence=round(normalized_scores[best_category], 4),
                evidence_keywords=found_evidence[best_category][:5],
                category_scores=normalized_scores,
            )

        # Calibrate confidence based on absolute score dominance
        calibrated_conf = min(0.99, max(0.50, normalized_scores[best_category] * (1.0 - 0.2 / (1.0 + best_raw / 10))))

        return ClassificationResult(
            predicted_type=best_category,
            confidence=round(calibrated_conf, 4),
            evidence_keywords=found_evidence[best_category][:8],
            category_scores=normalized_scores,
        )
