"""API route definitions.

All endpoints are async-friendly FastAPI handlers. LLM / workflow calls are
synchronous under the hood (Groq SDK), so they are dispatched to a worker thread
via ``run_in_threadpool`` to avoid blocking the event loop.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.schemas.complaint import (
    ChatRequest,
    ChatResponse,
    ComplaintData,
    ComplaintOut,
    EditComplaintRequest,
    EditComplaintResponse,
    EditDocumentRequest,
    EditDocumentResponse,
    ExtractComplaintRequest,
    ExtractComplaintResponse,
    RiskAssessmentData,
    RiskAssessmentRequest,
    SaveComplaintRequest,
    SaveComplaintResponse,
    UploadResponse,
)
from app.services import complaint_service as svc
from app.services.document_extractor import ExtractionError, extract_text
from app.services.llm import LLMError
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


# --------------------------------------------------------------------------- #
# Upload / extraction
# --------------------------------------------------------------------------- #
@router.post("/upload", response_model=UploadResponse, tags=["documents"])
async def upload_document(file: UploadFile = File(...)) -> UploadResponse:
    """Extract embedded text from an uploaded PDF/DOCX/TXT/email file."""
    data = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds {settings.max_upload_size_mb} MB limit.",
        )
    try:
        text = await run_in_threadpool(extract_text, file.filename or "upload", data)
    except ExtractionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return UploadResponse(
        filename=file.filename or "upload",
        extracted_text=text,
        char_count=len(text),
    )


@router.post("/extract", response_model=ExtractComplaintResponse, tags=["ai"])
async def extract_complaint(
    body: ExtractComplaintRequest, db: Session = Depends(get_db)
) -> ExtractComplaintResponse:
    """Run the full LangGraph intake pipeline over text/document input."""
    session_id = body.session_id or str(uuid.uuid4())
    try:
        state = await run_in_threadpool(
            svc.run_intake_workflow,
            text=body.text,
            document_text=None,
            existing_complaint=(
                body.existing_complaint.model_dump()
                if body.existing_complaint
                else None
            ),
            source_document_name=body.source_document_name,
        )
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=f"AI service error: {exc}") from exc

    complaint = ComplaintData(**state.get("complaint_data", {}))
    risk = (
        RiskAssessmentData(**state["risk_assessment"])
        if state.get("risk_assessment")
        else None
    )

    await run_in_threadpool(
        svc.log_message,
        db,
        session_id=session_id,
        role="user",
        content=body.text[:5000],
        message_type="intake",
    )

    return ExtractComplaintResponse(
        complaint=complaint,
        understanding=state.get("understanding"),
        missing_fields=state.get("missing_fields", []),
        validation_notes=state.get("validation_notes", []),
        risk_assessment=risk,
        assistant_message=state.get("assistant_message"),
        extracted_text=body.text,
    )


# --------------------------------------------------------------------------- #
# Natural-language editing
# --------------------------------------------------------------------------- #
@router.post("/edit-complaint", response_model=EditComplaintResponse, tags=["ai"])
async def edit_complaint(body: EditComplaintRequest) -> EditComplaintResponse:
    try:
        result = await run_in_threadpool(
            svc.edit_complaint, body.instruction, body.current_complaint
        )
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=f"AI service error: {exc}") from exc

    changed = result["changed_fields"]
    msg = (
        f"Updated: {', '.join(changed)}." if changed
        else "No changes were needed for that instruction."
    )
    return EditComplaintResponse(
        complaint=result["complaint"], changed_fields=changed, assistant_message=msg
    )


@router.post("/edit-document", response_model=EditDocumentResponse, tags=["ai"])
async def edit_document(body: EditDocumentRequest) -> EditDocumentResponse:
    try:
        result = await run_in_threadpool(
            svc.edit_document,
            body.instruction,
            body.document_text,
            body.current_complaint,
        )
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=f"AI service error: {exc}") from exc

    return EditDocumentResponse(
        document_text=result["document_text"],
        complaint=result["complaint"],
        assistant_message="Document updated and complaint fields re-derived.",
    )


# --------------------------------------------------------------------------- #
# Risk assessment
# --------------------------------------------------------------------------- #
@router.post("/risk-assessment", response_model=RiskAssessmentData, tags=["ai"])
async def risk_assessment(body: RiskAssessmentRequest) -> RiskAssessmentData:
    try:
        return await run_in_threadpool(svc.generate_risk_assessment, body.complaint)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=f"AI service error: {exc}") from exc


# --------------------------------------------------------------------------- #
# Chat
# --------------------------------------------------------------------------- #
@router.post("/chat", response_model=ChatResponse, tags=["ai"])
async def chat(body: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    session_id = body.session_id or str(uuid.uuid4())
    try:
        reply = await run_in_threadpool(
            svc.chat, body.message, body.complaint, body.risk_assessment, body.history
        )
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=f"AI service error: {exc}") from exc

    await run_in_threadpool(
        svc.log_message, db, session_id=session_id, role="user", content=body.message
    )
    await run_in_threadpool(
        svc.log_message,
        db,
        session_id=session_id,
        role="assistant",
        content=reply,
    )
    return ChatResponse(reply=reply)


# --------------------------------------------------------------------------- #
# Persistence
# --------------------------------------------------------------------------- #
@router.post("/complaints", response_model=SaveComplaintResponse, tags=["complaints"])
async def save_complaint(
    body: SaveComplaintRequest, db: Session = Depends(get_db)
) -> SaveComplaintResponse:
    record = await run_in_threadpool(
        svc.save_complaint,
        db,
        complaint=body.complaint,
        risk=body.risk_assessment,
        extracted_text=body.extracted_text,
        source_document_name=body.source_document_name,
        session_id=body.session_id,
    )
    return SaveComplaintResponse(
        id=record.id,
        message="Complaint saved successfully.",
        complaint=_to_complaint_out(record),
    )


@router.get("/complaints", response_model=list[ComplaintOut], tags=["complaints"])
async def list_complaints(
    limit: int = 100, offset: int = 0, db: Session = Depends(get_db)
) -> list[ComplaintOut]:
    records = await run_in_threadpool(svc.list_complaints, db, limit, offset)
    return [_to_complaint_out(r) for r in records]


@router.get(
    "/complaints/{complaint_id}", response_model=ComplaintOut, tags=["complaints"]
)
async def get_complaint(
    complaint_id: str, db: Session = Depends(get_db)
) -> ComplaintOut:
    record = await run_in_threadpool(svc.get_complaint, db, complaint_id)
    if not record:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    return _to_complaint_out(record)


# --------------------------------------------------------------------------- #
# Mapping helper
# --------------------------------------------------------------------------- #
def _to_complaint_out(record) -> ComplaintOut:
    latest_risk = record.risk_assessments[0] if record.risk_assessments else None
    risk_data = (
        RiskAssessmentData.model_validate(latest_risk) if latest_risk else None
    )
    base = ComplaintData.model_validate(record).model_dump()
    return ComplaintOut(
        **base,
        id=record.id,
        status=record.status,
        source_document_name=record.source_document_name,
        created_at=record.created_at,
        updated_at=record.updated_at,
        risk_assessment=risk_data,
    )
