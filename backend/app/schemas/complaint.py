"""Pydantic schemas for request/response validation and serialisation.

`ComplaintData` is the canonical structured shape the LLM is asked to produce
and the form on the frontend binds to. Keeping one schema shared between the
workflow, the API and the DB mapping keeps the contract consistent.
"""
from datetime import datetime
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

# Controlled vocabularies surfaced to the LLM and the UI dropdowns.
COMPLAINT_SOURCES = [
    "Hospital", "Pharmacy", "Distributor", "Patient",
    "Healthcare Professional", "Regulatory Body", "Internal", "Other",
]
COMPLAINT_TYPES = [
    "Product Quality Defect", "Packaging Defect", "Labeling Error",
    "Contamination", "Adverse Event", "Efficacy Issue",
    "Foreign Particle", "Broken/Damaged Product", "Wrong Product/Mix-up",
    "Temperature Excursion", "Documentation Error", "Other",
]
SEVERITY_LEVELS = ["Low", "Medium", "High", "Critical"]
PRIORITY_LEVELS = ["Low", "Medium", "High", "Urgent"]
RISK_LEVELS = ["Low", "Medium", "High", "Critical"]


# --------------------------------------------------------------------------- #
# Core structured complaint
# --------------------------------------------------------------------------- #
class ComplaintData(BaseModel):
    """The structured complaint form fields (AI-populated)."""

    model_config = ConfigDict(from_attributes=True)

    # Customer details
    complaint_source: Optional[str] = None
    customer_name: Optional[str] = None

    # Product & batch identification
    product_name: Optional[str] = None
    product_strength: Optional[str] = None
    batch_number: Optional[str] = None
    manufacturing_date: Optional[str] = None
    expiry_date: Optional[str] = None
    quantity_affected: Optional[str] = None

    # Complaint details
    complaint_type: Optional[str] = None
    complaint_date: Optional[str] = None
    description: Optional[str] = None

    # Initial assessment
    initial_severity: Optional[str] = None
    priority: Optional[str] = None


class RiskAssessmentData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    risk_level: Optional[str] = None
    reasoning: Optional[str] = None
    patient_impact: Optional[str] = None
    business_impact: Optional[str] = None
    confidence_score: Optional[float] = Field(default=None, ge=0, le=1)
    complaint_summary: Optional[str] = None
    possible_root_cause: Optional[str] = None
    suggested_capa: Optional[str] = None
    regulatory_concerns: Optional[str] = None
    recommended_actions: Optional[List[str]] = None


# --------------------------------------------------------------------------- #
# API request bodies
# --------------------------------------------------------------------------- #
class ExtractComplaintRequest(BaseModel):
    text: str = Field(..., description="Natural-language complaint or document text")
    session_id: Optional[str] = None
    source_document_name: Optional[str] = None
    existing_complaint: Optional[ComplaintData] = None


class EditComplaintRequest(BaseModel):
    instruction: str = Field(..., description="Natural-language edit instruction")
    current_complaint: ComplaintData
    session_id: Optional[str] = None


class EditDocumentRequest(BaseModel):
    instruction: str
    document_text: str
    current_complaint: Optional[ComplaintData] = None
    session_id: Optional[str] = None


class RiskAssessmentRequest(BaseModel):
    complaint: ComplaintData
    session_id: Optional[str] = None


class ChatRequest(BaseModel):
    message: str
    complaint: Optional[ComplaintData] = None
    risk_assessment: Optional[RiskAssessmentData] = None
    history: List["ChatMessage"] = Field(default_factory=list)
    session_id: Optional[str] = None


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str


class SaveComplaintRequest(BaseModel):
    complaint: ComplaintData
    risk_assessment: Optional[RiskAssessmentData] = None
    extracted_text: Optional[str] = None
    source_document_name: Optional[str] = None
    session_id: Optional[str] = None


# --------------------------------------------------------------------------- #
# API responses
# --------------------------------------------------------------------------- #
class ExtractComplaintResponse(BaseModel):
    complaint: ComplaintData
    understanding: Optional[str] = None
    missing_fields: List[str] = Field(default_factory=list)
    validation_notes: List[str] = Field(default_factory=list)
    risk_assessment: Optional[RiskAssessmentData] = None
    assistant_message: Optional[str] = None
    extracted_text: Optional[str] = None


class EditComplaintResponse(BaseModel):
    complaint: ComplaintData
    changed_fields: List[str] = Field(default_factory=list)
    assistant_message: Optional[str] = None


class EditDocumentResponse(BaseModel):
    document_text: str
    complaint: Optional[ComplaintData] = None
    assistant_message: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str


class UploadResponse(BaseModel):
    filename: str
    extracted_text: str
    char_count: int


class ComplaintOut(ComplaintData):
    id: str
    status: str
    source_document_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    risk_assessment: Optional[RiskAssessmentData] = None


class SaveComplaintResponse(BaseModel):
    id: str
    message: str
    complaint: ComplaintOut


ChatRequest.model_rebuild()
