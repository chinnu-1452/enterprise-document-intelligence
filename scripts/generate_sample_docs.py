import sys
from pathlib import Path
import pymupdf
from PIL import Image, ImageDraw, ImageFont

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from backend.app.config import settings


def generate_sample_invoice_pdf(output_path: Path):
    """Generate a multi-page invoice PDF with line items, tax, and totals."""
    doc = pymupdf.open()

    # --- PAGE 1: Header, Vendor, Customer, Items 1-5 ---
    page1 = doc.new_page(width=595, height=842)  # A4 standard
    p1_text = """
======================================================================
                         TAX INVOICE
======================================================================
Invoice Number: INV-2026-8842
Invoice Date:   2026-11-10
Due Date:       2026-11-25
Currency:       INR
GSTIN / Tax ID: 27AABCT9981K1Z2

VENDOR DETAILS:
Apex Global Technologies Pvt Ltd
Plot 45, Tech Park Phase 2, Hinjewadi
Pune, Maharashtra, India - 411057
Email: billing@apexglobaltech.com

CUSTOMER DETAILS:
Nexus Enterprise Solutions Corp
Tower B, Cyber City, Sector 24
Gurugram, Haryana, India - 122002
Contact: accounts@nexuscorp.com

----------------------------------------------------------------------
LINE ITEMS (Page 1 of 2):
----------------------------------------------------------------------
No.  Description                     Qty   Unit Price (INR)  Total (INR)
1.   Cloud Architecture Consulting   10    12000.00          120000.00
2.   Kubernetes Cluster Deployment    2    45000.00           90000.00
3.   CI/CD Pipeline Automation        1    35000.00           35000.00
4.   Security Vulnerability Audit     1    50000.00           50000.00
5.   API Gateway Integration          3    15000.00           45000.00

[Continued on Next Page...]
----------------------------------------------------------------------
"""
    page1.insert_text((40, 50), p1_text, fontsize=10, fontname="courier")

    # --- PAGE 2: Continuation Line Items 6-8, Subtotal, Tax, Grand Total ---
    page2 = doc.new_page(width=595, height=842)
    p2_text = """
======================================================================
                         TAX INVOICE (CONTINUED)
======================================================================
Invoice Number: INV-2026-8842  |  Invoice Date: 2026-11-10  |  Page 2 of 2

----------------------------------------------------------------------
LINE ITEMS (Page 2 of 2):
----------------------------------------------------------------------
No.  Description                     Qty   Unit Price (INR)  Total (INR)
6.   Database Sharding & Migration    1    60000.00           60000.00
7.   Monitoring & Alerting Setup      2    20000.00           40000.00
8.   Technical Documentation Handover 1    10000.00           10000.00
----------------------------------------------------------------------

FINANCIAL SUMMARY:
----------------------------------------------------------------------
Subtotal:                                            INR   450,000.00
CGST @ 9%:                                           INR    40,500.00
SGST @ 9%:                                           INR    40,500.00
Total Tax (18%):                                     INR    81,000.00
Discount:                                            INR         0.00
GRAND TOTAL AMOUNT:                                  INR   531,000.00
----------------------------------------------------------------------

Payment Terms: Net 15 Days
Bank Name:     National Enterprise Bank
Account No:    987654321012
IFSC Code:     NEBK0001234

Authorized Signatory:
Apex Global Technologies Pvt Ltd
"""
    page2.insert_text((40, 50), p2_text, fontsize=10, fontname="courier")

    doc.save(str(output_path))
    doc.close()
    print(f"Generated invoice: {output_path}")


def generate_sample_contract_pdf(output_path: Path):
    """Generate a legal contract PDF."""
    doc = pymupdf.open()
    page1 = doc.new_page(width=595, height=842)
    p1_text = """
======================================================================
                   MASTER SERVICES AGREEMENT
======================================================================
Contract ID:     AGR-2026-CT-091
Contract Title:  Enterprise Software Development & Support Agreement
Effective Date:  2026-01-01
Expiration Date: 2027-12-31
Contract Value:  USD 250,000.00

PARTIES INVOLVED:
This Agreement is entered into by and between:
1. Client: Horizon Financial Group LLC, located at New York, USA.
2. Service Provider: Apex Digital Innovations Inc., located at San Francisco, USA.

SECTION 1: SCOPE OF SERVICES
The Service Provider agrees to deliver enterprise intelligent software
systems, cloud maintenance, and SLA support as specified in Schedule A.

SECTION 2: PAYMENT TERMS
The Client shall remit payment within 30 days of invoice receipt.

SECTION 3: CONFIDENTIALITY
Each party shall protect the Confidential Information of the other
party with the same standard of care used to protect its own sensitive
data, but in no event less than reasonable care.

SECTION 4: TERMINATION CLAUSE
Either party may terminate this agreement with 60 days written notice
in the event of a material breach uncured within 30 days.

SECTION 5: GOVERNING LAW
This Agreement shall be governed by and construed in accordance with
the laws of the State of Delaware, USA.
======================================================================
"""
    page1.insert_text((40, 50), p1_text, fontsize=10, fontname="courier")
    doc.save(str(output_path))
    doc.close()
    print(f"Generated contract: {output_path}")


def generate_sample_form_pdf(output_path: Path):
    """Generate a structured business form PDF."""
    doc = pymupdf.open()
    page1 = doc.new_page(width=595, height=842)
    p1_text = """
======================================================================
               VENDOR ONBOARDING APPLICATION FORM
======================================================================
Form Type:        Vendor Registration Form
Application ID:   APP-FORM-2026-441
Submission Date:  2026-11-15

APPLICANT INFORMATION:
Full Name:        Rajesh Kumar Sharma
Entity Name:      Sharma Logistics & Freight Services
Email Address:    contact@sharmalogistics.in
Contact Number:   +91-9820011223
Registered Address: 12 Industrial Area, Sector 5, Navi Mumbai - 400705

BUSINESS IDENTIFICATION:
PAN Number:       ABCPS1234K
GSTIN:            27ABCPS1234K1Z5
Entity Type:      [X] Private Limited   [ ] Partnership   [ ] Proprietorship

DECLARATION & SIGNATURE:
I hereby certify that all information furnished above is accurate.
Signature Present: YES
Signed By: Rajesh Sharma
Date Signed: 2026-11-15
======================================================================
"""
    page1.insert_text((40, 50), p1_text, fontsize=10, fontname="courier")
    doc.save(str(output_path))
    doc.close()
    print(f"Generated form: {output_path}")


def generate_sample_invoice_image(output_path: Path):
    """Generate a synthetic invoice image (PNG) for image-upload verification."""
    img = Image.new("RGB", (800, 1000), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    lines = [
        "TAX INVOICE - SCAN COPY",
        "--------------------------------------------------",
        "Invoice Number: INV-IMAGE-9901",
        "Invoice Date:   2026-11-12",
        "Vendor:         QuickPrint Supplies Ltd",
        "Customer:       Global Marketing Hub",
        "Currency:       USD",
        "",
        "Item               Qty    Price      Total",
        "Premium Paper      50     $10.00     $500.00",
        "Toner Cartridge    4      $125.00    $500.00",
        "",
        "Subtotal:                             $1000.00",
        "Tax (10%):                            $100.00",
        "Total Amount:                         $1100.00",
    ]

    y = 50
    for line in lines:
        draw.text((50, y), line, fill=(0, 0, 0))
        y += 35

    img.save(str(output_path))
    print(f"Generated invoice image: {output_path}")


if __name__ == "__main__":
    settings.ensure_directories()
    samples_dir = settings.SAMPLE_DIR
    generate_sample_invoice_pdf(samples_dir / "sample_invoice.pdf")
    generate_sample_contract_pdf(samples_dir / "sample_contract.pdf")
    generate_sample_form_pdf(samples_dir / "sample_form.pdf")
    generate_sample_invoice_image(samples_dir / "sample_invoice.png")
    print("All sample documents successfully generated in data/samples/")
