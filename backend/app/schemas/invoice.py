from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class InvoiceLineItem(BaseModel):
    """Line item in an invoice table."""
    item_number: Optional[int] = None
    description: str = Field(..., description="Description of the service or product")
    quantity: float = Field(1.0, description="Quantity billed")
    unit_price: float = Field(0.0, description="Unit price per item")
    tax_rate: Optional[float] = Field(None, description="Tax percentage, e.g. 18.0 for 18%")
    line_total: float = Field(..., description="Line total amount")


class InvoiceExtraction(BaseModel):
    """Schema for extracted structured invoice data."""
    document_type: str = "invoice"
    invoice_number: str = Field(..., description="Unique invoice identifier")
    invoice_date: str = Field(..., description="Invoice date in YYYY-MM-DD format if standardizable")
    due_date: Optional[str] = Field(None, description="Due date for payment")
    vendor_name: str = Field(..., description="Seller or supplier name")
    vendor_address: Optional[str] = None
    customer_name: str = Field(..., description="Buyer or client name")
    customer_address: Optional[str] = None
    gst_number: Optional[str] = Field(None, description="GSTIN, VAT, or Tax ID")
    currency: str = Field("INR", description="Currency symbol or code (e.g. INR, USD, EUR)")
    subtotal: float = Field(..., description="Subtotal amount before taxes and discounts")
    tax_amount: float = Field(0.0, description="Total applicable tax amount")
    discount: float = Field(0.0, description="Discount amount")
    total_amount: float = Field(..., description="Final invoice total amount")
    payment_terms: Optional[str] = None
    line_items: List[InvoiceLineItem] = Field(default_factory=list)

    @field_validator("total_amount")
    @classmethod
    def validate_positive_total(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Total amount cannot be negative")
        return v
