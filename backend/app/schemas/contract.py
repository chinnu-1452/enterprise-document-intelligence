from typing import List, Optional
from pydantic import BaseModel, Field


class ContractExtraction(BaseModel):
    """Schema for extracted structured contract data."""
    document_type: str = "contract"
    contract_id: Optional[str] = Field(None, description="Contract or agreement reference number")
    contract_title: str = Field(..., description="Formal title of the agreement")
    parties: List[str] = Field(default_factory=list, description="Names of the entering parties/entities")
    effective_date: Optional[str] = Field(None, description="Agreement commencement date")
    expiration_date: Optional[str] = Field(None, description="Agreement termination or expiry date")
    renewal_date: Optional[str] = None
    contract_value: Optional[str] = Field(None, description="Monetary value of the agreement")
    payment_terms: Optional[str] = None
    termination_clause: Optional[str] = Field(None, description="Summary of termination provisions")
    confidentiality_clause: Optional[str] = Field(None, description="Summary of confidentiality clause")
    governing_law: Optional[str] = Field(None, description="Jurisdiction or governing law")
    important_obligations: List[str] = Field(default_factory=list)
    key_dates: List[str] = Field(default_factory=list)
