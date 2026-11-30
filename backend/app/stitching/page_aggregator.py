from typing import List, Dict, Any, Tuple
from backend.app.stitching.table_stitcher import TableStitcher
from backend.app.models.base_extractor import FieldEvidence
from backend.app.utils.logging import logger


class PageAggregator:
    """Consolidates single-page extracted data and field evidence into a document-level record."""

    @classmethod
    def aggregate_multi_page_invoice(
        cls,
        page_payloads: List[Dict[str, Any]],
        all_evidences: List[FieldEvidence],
    ) -> Tuple[Dict[str, Any], List[FieldEvidence]]:
        """
        Aggregate multi-page invoice extractions.
        Header details are preserved from primary pages; line items stitched across all pages.
        """
        if not page_payloads:
            return {}, all_evidences

        # Base document metadata from first page
        primary = dict(page_payloads[0])

        # Extract line item lists from each page
        line_item_groups: List[List[Dict[str, Any]]] = []
        for p in page_payloads:
            items = p.get("line_items", [])
            if items:
                line_item_groups.append(items)

        # Stitch all line items
        consolidated_items = TableStitcher.stitch_line_items(line_item_groups)
        primary["line_items"] = consolidated_items

        # If later pages contain grand totals, inherit them
        for p in page_payloads[1:]:
            if p.get("total_amount") and float(p.get("total_amount") or 0.0) > 0:
                primary["total_amount"] = p["total_amount"]
            if p.get("subtotal") and float(p.get("subtotal") or 0.0) > 0:
                primary["subtotal"] = p["subtotal"]
            if p.get("tax_amount") and float(p.get("tax_amount") or 0.0) > 0:
                primary["tax_amount"] = p["tax_amount"]

        logger.info(
            f"Consolidated multi-page invoice: {len(page_payloads)} pages, "
            f"{len(consolidated_items)} stitched items, Total={primary.get('total_amount')}"
        )
        return primary, all_evidences
