import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    Text,
    JSON,
    ForeignKey,
)
from sqlalchemy.orm import relationship
from backend.app.database import Base


def generate_uuid() -> str:
    """Generate a 32-character hexadecimal UUID string."""
    return uuid.uuid4().hex


def utc_now() -> datetime:
    """Return timezone-aware current UTC time."""
    return datetime.now(timezone.utc)


class Document(Base):
    """Represents an uploaded document (PDF or image)."""
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    original_filename = Column(String(255), nullable=False)
    file_hash = Column(String(64), nullable=False, index=True)
    file_type = Column(String(32), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    file_path = Column(String(512), nullable=False)
    
    # Classification metadata
    predicted_type = Column(String(64), default="unknown")  # invoice, contract, form, unknown
    classification_confidence = Column(Float, default=0.0)
    
    # Processing lifecycle
    processing_status = Column(
        String(32), default="uploaded", index=True
    )  # uploaded, preprocessing, ocr_completed, extracted, routed, review_needed, completed, failed
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    # Relationships
    pages = relationship("DocumentPage", back_populates="document", cascade="all, delete-orphan")
    extraction_runs = relationship("ExtractionRun", back_populates="document", cascade="all, delete-orphan")
    review_tasks = relationship("ReviewTask", back_populates="document", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="document", cascade="all, delete-orphan")


class DocumentPage(Base):
    """Represents an individual page rendered from a document."""
    __tablename__ = "document_pages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, nullable=False)
    width = Column(Integer, default=0)
    height = Column(Integer, default=0)
    raw_image_path = Column(String(512), nullable=True)
    processed_image_path = Column(String(512), nullable=True)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    document = relationship("Document", back_populates="pages")
    ocr_data = relationship("PageOCRData", back_populates="page", uselist=False, cascade="all, delete-orphan")


class PageOCRData(Base):
    """Stores OCR tokens, bounding boxes, and full extracted page text."""
    __tablename__ = "page_ocr_data"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    page_id = Column(String(36), ForeignKey("document_pages.id", ondelete="CASCADE"), nullable=False, unique=True)
    raw_text = Column(Text, default="")
    tokens_and_boxes = Column(JSON, default=list)  # list of {text, bbox: [x0, y0, x1, y1], confidence}
    average_ocr_confidence = Column(Float, default=0.0)
    ocr_engine = Column(String(64), default="default")
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    page = relationship("DocumentPage", back_populates="ocr_data")


class ExtractionRun(Base):
    """Records an AI extraction execution run on a document."""
    __tablename__ = "extraction_runs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    model_backend = Column(String(64), nullable=False)
    model_version = Column(String(64), default="1.0")
    overall_confidence = Column(Float, default=0.0)
    routing_decision = Column(String(32), default="auto_accept")  # auto_accept, fallback, human_review
    latency_seconds = Column(Float, default=0.0)
    estimated_cost_usd = Column(Float, default=0.0)
    structured_json = Column(JSON, default=dict)
    validation_status = Column(String(32), default="valid")  # valid, warning, invalid
    validation_errors = Column(JSON, default=list)
    executed_at = Column(DateTime, default=utc_now)

    # Relationships
    document = relationship("Document", back_populates="extraction_runs")
    fields = relationship("ExtractedField", back_populates="extraction_run", cascade="all, delete-orphan")
    review_task = relationship("ReviewTask", back_populates="extraction_run", uselist=False)


class ExtractedField(Base):
    """Field-level extracted value with confidence and spatial grounding."""
    __tablename__ = "extracted_fields"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    extraction_run_id = Column(String(36), ForeignKey("extraction_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    field_name = Column(String(128), nullable=False, index=True)
    field_path = Column(String(256), nullable=False)  # JSONPath or dot notation (e.g. line_items[0].description)
    predicted_value = Column(Text, nullable=True)
    confidence_score = Column(Float, default=0.0)
    page_number = Column(Integer, default=1)
    bounding_box = Column(JSON, nullable=True)  # [x0, y0, x1, y1] if detected
    is_validated = Column(Boolean, default=True)
    requires_review = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    extraction_run = relationship("ExtractionRun", back_populates="fields")


class ReviewTask(Base):
    """Human-in-the-loop review item for uncertain or low-confidence extractions."""
    __tablename__ = "review_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    extraction_run_id = Column(String(36), ForeignKey("extraction_runs.id", ondelete="CASCADE"), nullable=False)
    review_status = Column(String(32), default="pending", index=True)  # pending, in_review, approved, rejected
    priority = Column(String(16), default="normal")  # low, normal, high, critical
    assigned_to = Column(String(128), nullable=True)
    review_notes = Column(Text, nullable=True)
    opened_at = Column(DateTime, default=utc_now)
    resolved_at = Column(DateTime, nullable=True)

    # Relationships
    document = relationship("Document", back_populates="review_tasks")
    extraction_run = relationship("ExtractionRun", back_populates="review_task")
    history = relationship("ReviewHistory", back_populates="review_task", cascade="all, delete-orphan")


class ReviewHistory(Base):
    """Audit record of manual modifications made during human review."""
    __tablename__ = "review_history"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    review_task_id = Column(String(36), ForeignKey("review_tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    field_name = Column(String(128), nullable=False)
    original_value = Column(Text, nullable=True)
    corrected_value = Column(Text, nullable=True)
    reviewer_id = Column(String(128), default="reviewer")
    timestamp = Column(DateTime, default=utc_now)

    # Relationships
    review_task = relationship("ReviewTask", back_populates="history")


class AuditLog(Base):
    """System-wide audit trail for compliance, traceability, and operations."""
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True, index=True)
    action_type = Column(String(64), nullable=False)  # upload, preprocess, ocr, extract, route, review_edit, approve, export
    details_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    document = relationship("Document", back_populates="audit_logs")
