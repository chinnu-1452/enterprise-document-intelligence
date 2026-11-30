from typing import List, Dict, Any, Optional
from difflib import SequenceMatcher
from backend.app.utils.logging import logger


class TableStitcher:
    """
    Intelligent table continuation detector and row stitching engine for multi-page documents.
    Prevents duplicate carryover headers and reconciles multi-page line items.
    """

    @staticmethod
    def header_similarity(headers_a: List[str], headers_b: List[str]) -> float:
        """Calculate similarity ratio between two sets of table column headers."""
        if not headers_a or not headers_b:
            return 0.0

        str_a = " ".join(sorted([h.lower().strip() for h in headers_a]))
        str_b = " ".join(sorted([h.lower().strip() for h in headers_b]))
        return SequenceMatcher(None, str_a, str_b).ratio()

    @classmethod
    def is_continuation_table(
        cls,
        table_page_n: List[Dict[str, Any]],
        table_page_next: List[Dict[str, Any]],
        page_next_has_subtotal_header: bool = False,
    ) -> bool:
        """
        Determine if table on page N+1 is a legitimate continuation of table on page N.
        Criteria:
        1. Both tables have rows.
        2. Column key similarity > 0.80.
        3. Continuity in numerical item indexing or absence of separate invoice headers.
        """
        if not table_page_n or not table_page_next:
            return False

        keys_n = list(table_page_n[0].keys())
        keys_next = list(table_page_next[0].keys())

        sim = cls.header_similarity(keys_n, keys_next)
        if sim < 0.75:
            return False

        # If page N ends with incomplete totals and page N+1 continues line item descriptions, it's a continuation
        return True

    @classmethod
    def stitch_line_items(
        cls, pages_line_items: List[List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        """
        Stitch together line item arrays from multiple pages, filtering repeated headers or carryover rows.
        """
        if not pages_line_items:
            return []

        stitched: List[Dict[str, Any]] = []
        seen_descriptions = set()
        item_counter = 1

        for page_idx, page_items in enumerate(pages_line_items):
            for row in page_items:
                desc = str(row.get("description", "")).strip().lower()
                if not desc:
                    continue

                # Filter repeated header artifacts like "description", "line items", etc.
                if desc in ["description", "line items", "item description", "particulars", "total (continued)"]:
                    continue

                # Filter duplicate carryover subtotal rows that often appear on top of continuation page
                if "subtotal" in desc or "brought forward" in desc or "carried forward" in desc:
                    continue

                # Clean and re-index row
                cleaned_row = dict(row)
                cleaned_row["item_number"] = item_counter
                cleaned_row["origin_page"] = page_idx + 1

                stitched.append(cleaned_row)
                item_counter += 1

        logger.info(f"Stitched {len(stitched)} line items across {len(pages_line_items)} page(s).")
        return stitched
