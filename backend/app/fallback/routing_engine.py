from enum import Enum
from backend.app.config import settings
from backend.app.utils.logging import logger


class RoutingDecision(str, Enum):
    AUTO_ACCEPT = "auto_accept"
    FALLBACK = "fallback"
    HUMAN_REVIEW = "human_review"


class RoutingEngine:
    """Evaluates extraction results against confidence thresholds to decide processing routes."""

    @classmethod
    def evaluate_route(
        cls, overall_confidence: float, validation_status: str, has_anomalies: bool
    ) -> RoutingDecision:
        """
        Determine whether extraction can be automatically accepted, requires model fallback,
        or must escalate directly to the human review queue.
        """
        if validation_status != "valid" or has_anomalies:
            logger.info(
                f"Validation status={validation_status}, has_anomalies={has_anomalies} -> Routing to HUMAN_REVIEW"
            )
            return RoutingDecision.HUMAN_REVIEW

        if overall_confidence >= settings.CONFIDENCE_AUTO_ACCEPT:
            logger.info(f"Confidence {overall_confidence:.4f} >= {settings.CONFIDENCE_AUTO_ACCEPT} -> AUTO_ACCEPT")
            return RoutingDecision.AUTO_ACCEPT

        if overall_confidence >= settings.CONFIDENCE_FALLBACK:
            logger.info(
                f"Confidence {overall_confidence:.4f} between [{settings.CONFIDENCE_FALLBACK}, {settings.CONFIDENCE_AUTO_ACCEPT}) -> FALLBACK"
            )
            return RoutingDecision.FALLBACK

        logger.info(f"Confidence {overall_confidence:.4f} < {settings.CONFIDENCE_FALLBACK} -> HUMAN_REVIEW")
        return RoutingDecision.HUMAN_REVIEW
