from pathlib import Path
from typing import List, Optional, Tuple
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.models.db_models import Document, DocumentPage, AuditLog
from backend.app.document_processing.pdf_processor import PDFProcessor
from backend.app.utils.security import (
    sanitize_filename,
    compute_file_hash,
    validate_file_signature,
)
from backend.app.utils.logging import logger


class DocumentService:
    """Business logic service managing document ingestion, storage, and page preprocessing."""

    @classmethod
    async def ingest_upload(cls, file: UploadFile, db: Session) -> Document:
        """Validate, store, and preprocess an uploaded file."""
        original_name = file.filename or "unknown_file"
        clean_filename = sanitize_filename(original_name)
        ext = Path(clean_filename).suffix.lower().lstrip(".")

        if ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File extension '{ext}' is not supported. Allowed: {sorted(list(settings.ALLOWED_EXTENSIONS))}",
            )

        # Read content and enforce size limits
        content = await file.read()
        file_size = len(content)

        if file_size == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        if file_size > settings.MAX_UPLOAD_SIZE_BYTES:
            max_mb = settings.MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds maximum allowed upload size of {max_mb} MB.",
            )

        # Validate file header signature (magic bytes)
        is_valid_sig, sig_msg = validate_file_signature(content, clean_filename)
        if not is_valid_sig:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file content signature for '{clean_filename}': {sig_msg}",
            )

        # Calculate file hash
        file_hash = compute_file_hash(content)

        # Save to disk
        settings.ensure_directories()
        unique_prefix = file_hash[:12]
        saved_filename = f"{unique_prefix}_{clean_filename}"
        saved_path = settings.UPLOAD_DIR / saved_filename

        with open(saved_path, "wb") as f_out:
            f_out.write(content)

        # Create database record
        doc = Document(
            original_filename=clean_filename,
            file_hash=file_hash,
            file_type=file.content_type or f"application/{ext}",
            file_size_bytes=file_size,
            file_path=str(saved_path),
            processing_status="uploaded",
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        # Record audit log
        audit = AuditLog(
            document_id=doc.id,
            action_type="upload",
            details_json={
                "filename": clean_filename,
                "file_size": file_size,
                "file_hash": file_hash,
            },
        )
        db.add(audit)
        db.commit()

        logger.info(f"Document uploaded: ID={doc.id}, Name={clean_filename}, Size={file_size} bytes")

        # Process pages immediately
        try:
            cls.process_pages(doc, db)
        except Exception as e:
            doc.processing_status = "failed"
            doc.error_message = str(e)
            db.commit()
            logger.error(f"Page processing failed for document {doc.id}: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Page rendering failed: {str(e)}")

        db.refresh(doc)
        return doc

    @classmethod
    def process_pages(cls, doc: Document, db: Session) -> List[DocumentPage]:
        """Render raw and preprocessed page images and persist DocumentPage records."""
        doc.processing_status = "preprocessing"
        db.commit()

        file_path = Path(doc.file_path)
        doc_proc_dir = settings.PROCESSED_DIR / doc.id

        if file_path.suffix.lower() == ".pdf":
            page_meta_list = PDFProcessor.process_pdf(file_path, doc_proc_dir)
        else:
            page_meta_list = PDFProcessor.process_single_image(file_path, doc_proc_dir)

        # Clear existing pages if re-running
        db.query(DocumentPage).filter(DocumentPage.document_id == doc.id).delete()

        created_pages: List[DocumentPage] = []
        for meta in page_meta_list:
            page = DocumentPage(
                document_id=doc.id,
                page_number=meta["page_number"],
                width=meta["width"],
                height=meta["height"],
                raw_image_path=meta["raw_image_path"],
                processed_image_path=meta["processed_image_path"],
            )
            db.add(page)
            created_pages.append(page)

        doc.processing_status = "preprocessing_completed"
        db.commit()
        logger.info(f"Rendered and preprocessed {len(created_pages)} page(s) for document {doc.id}")
        return created_pages

    @staticmethod
    def get_document(document_id: str, db: Session) -> Optional[Document]:
        """Fetch document by primary key ID."""
        return db.query(Document).filter(Document.id == document_id).first()

    @staticmethod
    def list_documents(
        db: Session,
        skip: int = 0,
        limit: int = 50,
        doc_type: Optional[str] = None,
        status: Optional[str] = None,
    ) -> Tuple[List[Document], int]:
        """Query documents with filtering and pagination."""
        query = db.query(Document)
        if doc_type:
            query = query.filter(Document.predicted_type == doc_type)
        if status:
            query = query.filter(Document.processing_status == status)

        total = query.count()
        docs = query.order_by(Document.created_at.desc()).offset(skip).limit(limit).all()
        return docs, total

    @staticmethod
    def delete_document(document_id: str, db: Session) -> bool:
        """Delete document and its associated records."""
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            return False

        db.delete(doc)
        db.commit()
        logger.info(f"Deleted document ID={document_id}")
        return True
