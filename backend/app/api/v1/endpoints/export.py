import json
import io
import csv
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session
import openpyxl

from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.db_models import Document, ExtractionRun

router = APIRouter(prefix="/documents", tags=["Export"])


@router.get("/{document_id}/export")
def export_document_data(
    document_id: str,
    format: str = Query("json", pattern="^(json|csv|excel)$"),
    db: Session = Depends(get_db),
):
    """
    Export verified structured data for a document in JSON, CSV, or formatted Excel (.xlsx).
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    run = (
        db.query(ExtractionRun)
        .filter(ExtractionRun.document_id == document_id)
        .order_by(ExtractionRun.executed_at.desc())
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="No extraction data available for this document.")

    data = run.structured_json or {}
    settings.ensure_directories()
    safe_base = Path(doc.original_filename).stem

    # 1. JSON Export
    if format == "json":
        json_content = json.dumps(data, indent=2)
        target_path = settings.EXPORT_DIR / f"{safe_base}_extracted.json"
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(json_content)
        return FileResponse(
            target_path,
            media_type="application/json",
            filename=f"{safe_base}_extracted.json",
        )

    # 2. CSV Export
    elif format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Field", "Value"])

        for k, v in data.items():
            if k != "line_items":
                writer.writerow([k, str(v)])

        # If line items present, write a separator and table
        line_items = data.get("line_items", [])
        if line_items and isinstance(line_items, list):
            writer.writerow([])
            writer.writerow(["--- LINE ITEMS ---"])
            headers = list(line_items[0].keys())
            writer.writerow(headers)
            for item in line_items:
                writer.writerow([item.get(h, "") for h in headers])

        target_path = settings.EXPORT_DIR / f"{safe_base}_extracted.csv"
        with open(target_path, "w", encoding="utf-8", newline="") as f:
            f.write(output.getvalue())

        return FileResponse(
            target_path,
            media_type="text/csv",
            filename=f"{safe_base}_extracted.csv",
        )

    # 3. Excel Export
    elif format == "excel":
        wb = openpyxl.Workbook()
        ws_summary = wb.active
        ws_summary.title = "Document Summary"

        ws_summary.append(["Field Name", "Extracted Value"])
        ws_summary.column_dimensions["A"].width = 30
        ws_summary.column_dimensions["B"].width = 50

        for k, v in data.items():
            if k != "line_items":
                ws_summary.append([str(k), str(v)])

        line_items = data.get("line_items", [])
        if line_items and isinstance(line_items, list):
            ws_items = wb.create_sheet(title="Line Items")
            headers = list(line_items[0].keys())
            ws_items.append(headers)
            for item in line_items:
                ws_items.append([item.get(h, "") for h in headers])

        target_path = settings.EXPORT_DIR / f"{safe_base}_extracted.xlsx"
        wb.save(str(target_path))

        return FileResponse(
            target_path,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=f"{safe_base}_extracted.xlsx",
        )
