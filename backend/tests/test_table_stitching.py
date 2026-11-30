from backend.app.stitching.table_stitcher import TableStitcher
from backend.app.stitching.page_aggregator import PageAggregator
from backend.app.models.base_extractor import FieldEvidence


def test_header_similarity():
    """Verify column header comparison correctly calculates similarity ratios."""
    headers1 = ["description", "quantity", "unit_price", "total"]
    headers2 = ["description", "quantity", "unit_price", "line_total"]
    sim = TableStitcher.header_similarity(headers1, headers2)
    assert sim >= 0.70

    unrelated = ["applicant_name", "date_of_birth", "address"]
    sim_unrelated = TableStitcher.header_similarity(headers1, unrelated)
    assert sim_unrelated < 0.30


def test_table_continuation_detection():
    """Verify TableStitcher detects matching table continuation across pages."""
    p1_table = [{"description": "Item 1", "quantity": 1, "unit_price": 100, "line_total": 100}]
    p2_table = [{"description": "Item 2", "quantity": 2, "unit_price": 200, "line_total": 400}]
    assert TableStitcher.is_continuation_table(p1_table, p2_table) is True


def test_stitch_line_items_filtering():
    """Verify stitching concatenates rows and discards carryover/repeated headers."""
    p1_items = [
        {"description": "Consulting Service", "quantity": 10, "unit_price": 1000, "line_total": 10000},
        {"description": "Subtotal Carried Forward", "quantity": 0, "unit_price": 0, "line_total": 10000},
    ]
    p2_items = [
        {"description": "Description", "quantity": 0, "unit_price": 0, "line_total": 0},  # Repeated header
        {"description": "Cloud Deployment", "quantity": 1, "unit_price": 5000, "line_total": 5000},
    ]

    stitched = TableStitcher.stitch_line_items([p1_items, p2_items])
    assert len(stitched) == 2  # Consulting Service + Cloud Deployment
    assert stitched[0]["description"] == "Consulting Service"
    assert stitched[0]["item_number"] == 1
    assert stitched[0]["origin_page"] == 1
    assert stitched[1]["description"] == "Cloud Deployment"
    assert stitched[1]["item_number"] == 2
    assert stitched[1]["origin_page"] == 2


def test_page_aggregator_multi_page():
    """Verify PageAggregator merges header from page 1, line items from all pages, totals from page 2."""
    p1 = {
        "invoice_number": "INV-101",
        "vendor_name": "Apex Tech",
        "customer_name": "Client Corp",
        "line_items": [
            {"description": "Item 1", "quantity": 1, "unit_price": 500, "line_total": 500}
        ],
    }
    p2 = {
        "line_items": [
            {"description": "Item 2", "quantity": 2, "unit_price": 250, "line_total": 500}
        ],
        "subtotal": 1000.0,
        "tax_amount": 180.0,
        "total_amount": 1180.0,
    }
    evidences = [
        FieldEvidence(field_name="invoice_number", field_path="invoice_number", predicted_value="INV-101", page_number=1),
        FieldEvidence(field_name="total_amount", field_path="total_amount", predicted_value=1180.0, page_number=2),
    ]

    aggregated, evs = PageAggregator.aggregate_multi_page_invoice([p1, p2], evidences)
    assert aggregated["invoice_number"] == "INV-101"
    assert len(aggregated["line_items"]) == 2
    assert aggregated["total_amount"] == 1180.0
    assert len(evs) == 2
