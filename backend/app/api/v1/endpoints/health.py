from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.config import settings
from backend.app.database import get_db
from backend.app.schemas.common import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def get_health_status(db: Session = Depends(get_db)) -> HealthResponse:
    """Return system health status, database connectivity, and configuration metadata."""
    db_connected = False
    try:
        db.execute(text("SELECT 1"))
        db_connected = True
    except Exception:
        db_connected = False

    return HealthResponse(
        status="healthy" if db_connected else "degraded",
        version=settings.PROJECT_VERSION,
        environment=settings.ENVIRONMENT,
        database_connected=db_connected,
        supported_document_types=["invoice", "contract", "form"],
        active_model_backend=settings.DEFAULT_MODEL_BACKEND,
        timestamp=datetime.now(timezone.utc),
    )
