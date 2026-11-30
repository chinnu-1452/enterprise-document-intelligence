from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class FormExtraction(BaseModel):
    """Schema for extracted structured business form data."""
    document_type: str = "form"
    form_type: str = Field(..., description="Type of business application form")
    applicant_name: str = Field(..., description="Full name of applicant or registered individual")
    contact_number: Optional[str] = None
    email_address: Optional[str] = None
    address: Optional[str] = None
    application_id: Optional[str] = Field(None, description="Form or application tracking identifier")
    submission_date: Optional[str] = None
    identification_fields: Dict[str, str] = Field(default_factory=dict, description="e.g. PAN, GSTIN, National ID")
    checkbox_selections: Dict[str, bool] = Field(default_factory=dict, description="Status of identified checkboxes")
    signature_present: bool = Field(False, description="Whether an authorized signature is detected")
    signed_by: Optional[str] = None
    missing_required_fields: List[str] = Field(default_factory=list)
