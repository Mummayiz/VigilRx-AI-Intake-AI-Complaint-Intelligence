"""Business-logic service layer.

Sits between the API routes and the workflow / database. Keeps the route
handlers thin and testable and centralises all persistence.
"""
from __future__ import annotations

import json
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.complaint import (
    Complaint,
    ConversationHistory,
    RiskAssessment,
)
from app.schemas.complaint import (
    ChatMessage,
    ComplaintData,
    RiskAssessmentData,
)
from app.services.llm import llm_client
from app.utils.logger import get_logger
from app.workflow import prompts
from app.workflow.graph import get_workflow

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Workflow-backed operations
# --------------------------------------------------------------------------- #
def run_intake_workflow(
    *,
    text: str,
    document_text: str | None = None,
    existing_complaint: dict | None = None,
    source_document_name: str | None = None,
) -> dict[str, Any]:
    """Invoke the LangGraph pipeline and return its consolidated output."""
    workflow = get_workflow()
    initial: dict[str, Any] = {
        "raw_input": text or "",
        "document_text": document_text or "",
        "existing_complaint": existing_complaint,
        "source_document_name": source_document_name,
    }
    logger.info("Running intake workflow (doc=%s)", bool(document_text))
    final_state = workflow.invoke(initial)
    return final_state


def edit_complaint(instruction: str, current: ComplaintData) -> dict[str, Any]:
    """Apply a natural-language edit to a structured complaint via the LLM."""
    user = (
        f"CURRENT COMPLAINT:\n{json.dumps(current.model_dump(), indent=2)}\n\n"
        f"INSTRUCTION:\n{instruction}"
    )
    result = llm_client.complete_json(prompts.EDIT_COMPLAINT_SYSTEM, user)
    raw = result.get("complaint", result)
    updated = ComplaintData(**{k: raw.get(k) for k in ComplaintData.model_fields})
    changed = result.get("changed_fields", [])
    if not changed:
        changed = _diff_fields(current.model_dump(), updated.model_dump())
    return {"complaint": updated, "changed_fields": changed}


def edit_document(
    instruction: str, document_text: str, current: Optional[ComplaintData]
) -> dict[str, Any]:
    """Edit extracted document text via NL and re-derive the complaint."""
    user = (
        f"DOCUMENT TEXT:\n{document_text}\n\n"
        f"INSTRUCTION:\n{instruction}"
    )
    if current:
        user += f"\n\nCURRENT COMPLAINT:\n{json.dumps(current.model_dump(), indent=2)}"
    result = llm_client.complete_json(prompts.EDIT_DOCUMENT_SYSTEM, user)

    new_text = result.get("document_text", document_text)
    raw = result.get("complaint")
    complaint = None
    if raw:
        complaint = ComplaintData(**{k: raw.get(k) for k in ComplaintData.model_fields})
    return {"document_text": new_text, "complaint": complaint}


def generate_risk_assessment(complaint: ComplaintData) -> RiskAssessmentData:
    """Generate a standalone risk assessment for an existing complaint."""
    user = f"COMPLAINT DATA:\n{json.dumps(complaint.model_dump(), indent=2)}"
    result = llm_client.complete_json(prompts.RISK_SYSTEM, user)

    actions = result.get("recommended_actions")
    if isinstance(actions, str):
        actions = [actions]
    result["recommended_actions"] = actions or []
    score = result.get("confidence_score")
    if isinstance(score, (int, float)):
        result["confidence_score"] = max(0.0, min(1.0, float(score)))

    return RiskAssessmentData(
        **{k: result.get(k) for k in RiskAssessmentData.model_fields}
    )


def chat(
    message: str,
    complaint: Optional[ComplaintData],
    risk: Optional[RiskAssessmentData],
    history: list[ChatMessage],
) -> str:
    """Contextual assistant reply grounded in the current complaint."""
    context_parts = []
    if complaint:
        context_parts.append(
            "CURRENT COMPLAINT:\n" + json.dumps(complaint.model_dump(), indent=2)
        )
    if risk:
        context_parts.append(
            "RISK ASSESSMENT:\n" + json.dumps(risk.model_dump(), indent=2)
        )
    context = "\n\n".join(context_parts) if context_parts else "(no complaint loaded yet)"

    convo = ""
    for m in history[-8:]:  # keep recent turns for context without bloating tokens
        convo += f"{m.role.upper()}: {m.content}\n"

    user = f"{context}\n\nCONVERSATION SO FAR:\n{convo}\nUSER QUESTION:\n{message}"
    return llm_client.complete_text(prompts.CHAT_SYSTEM, user, temperature=0.3)


# --------------------------------------------------------------------------- #
# Persistence
# --------------------------------------------------------------------------- #
def save_complaint(
    db: Session,
    *,
    complaint: ComplaintData,
    risk: Optional[RiskAssessmentData],
    extracted_text: Optional[str],
    source_document_name: Optional[str],
    session_id: Optional[str],
) -> Complaint:
    """Persist a complaint plus its latest risk assessment."""
    record = Complaint(
        **complaint.model_dump(),
        extracted_text=extracted_text,
        source_document_name=source_document_name,
    )
    db.add(record)
    db.flush()  # assign record.id

    if risk:
        db.add(
            RiskAssessment(
                complaint_id=record.id,
                risk_level=risk.risk_level,
                reasoning=risk.reasoning,
                patient_impact=risk.patient_impact,
                business_impact=risk.business_impact,
                confidence_score=risk.confidence_score,
                complaint_summary=risk.complaint_summary,
                possible_root_cause=risk.possible_root_cause,
                suggested_capa=risk.suggested_capa,
                regulatory_concerns=risk.regulatory_concerns,
                recommended_actions=risk.recommended_actions,
            )
        )

    # Attach any prior session conversation to the saved complaint.
    if session_id:
        db.query(ConversationHistory).filter(
            ConversationHistory.session_id == session_id,
            ConversationHistory.complaint_id.is_(None),
        ).update({ConversationHistory.complaint_id: record.id})

    db.commit()
    db.refresh(record)
    logger.info("Saved complaint id=%s", record.id)
    return record


def list_complaints(db: Session, limit: int = 100, offset: int = 0) -> list[Complaint]:
    stmt = (
        select(Complaint)
        .options(selectinload(Complaint.risk_assessments))
        .order_by(Complaint.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


def get_complaint(db: Session, complaint_id: str) -> Complaint | None:
    stmt = (
        select(Complaint)
        .options(selectinload(Complaint.risk_assessments))
        .where(Complaint.id == complaint_id)
    )
    return db.scalars(stmt).first()


def log_message(
    db: Session,
    *,
    session_id: str,
    role: str,
    content: str,
    message_type: str = "chat",
    complaint_id: str | None = None,
    meta: dict | None = None,
) -> None:
    """Record a conversation message (best-effort, non-fatal)."""
    try:
        db.add(
            ConversationHistory(
                session_id=session_id,
                role=role,
                content=content,
                message_type=message_type,
                complaint_id=complaint_id,
                meta=meta,
            )
        )
        db.commit()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to log conversation message: %s", exc)
        db.rollback()


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _diff_fields(before: dict, after: dict) -> list[str]:
    return [k for k in after if before.get(k) != after.get(k)]
