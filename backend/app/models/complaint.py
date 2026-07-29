"""SQLAlchemy ORM models.

Three tables model the domain:
  * complaints            - the structured complaint record
  * risk_assessments      - one AI risk assessment per complaint (1:1 latest)
  * conversation_history  - chat / edit interactions tied to a complaint session
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)

    # Customer details
    complaint_source: Mapped[str | None] = mapped_column(String(120))
    customer_name: Mapped[str | None] = mapped_column(String(255))

    # Product & batch identification
    product_name: Mapped[str | None] = mapped_column(String(255))
    product_strength: Mapped[str | None] = mapped_column(String(120))
    batch_number: Mapped[str | None] = mapped_column(String(120))
    manufacturing_date: Mapped[str | None] = mapped_column(String(40))
    expiry_date: Mapped[str | None] = mapped_column(String(40))
    quantity_affected: Mapped[str | None] = mapped_column(String(80))

    # Complaint details
    complaint_type: Mapped[str | None] = mapped_column(String(120))
    complaint_date: Mapped[str | None] = mapped_column(String(40))
    description: Mapped[str | None] = mapped_column(Text)

    # Initial assessment
    initial_severity: Mapped[str | None] = mapped_column(String(40))
    priority: Mapped[str | None] = mapped_column(String(40))

    # Provenance
    source_document_name: Mapped[str | None] = mapped_column(String(255))
    extracted_text: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(40), default="Open")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )

    risk_assessments: Mapped[list["RiskAssessment"]] = relationship(
        back_populates="complaint",
        cascade="all, delete-orphan",
        order_by="desc(RiskAssessment.created_at)",
    )
    conversations: Mapped[list["ConversationHistory"]] = relationship(
        back_populates="complaint", cascade="all, delete-orphan"
    )


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    complaint_id: Mapped[str] = mapped_column(
        ForeignKey("complaints.id", ondelete="CASCADE"), index=True
    )

    risk_level: Mapped[str | None] = mapped_column(String(40))
    reasoning: Mapped[str | None] = mapped_column(Text)
    patient_impact: Mapped[str | None] = mapped_column(Text)
    business_impact: Mapped[str | None] = mapped_column(Text)
    confidence_score: Mapped[float | None] = mapped_column(Float)
    complaint_summary: Mapped[str | None] = mapped_column(Text)
    possible_root_cause: Mapped[str | None] = mapped_column(Text)
    suggested_capa: Mapped[str | None] = mapped_column(Text)
    regulatory_concerns: Mapped[str | None] = mapped_column(Text)
    recommended_actions: Mapped[dict | list | None] = mapped_column(JSON)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    complaint: Mapped["Complaint"] = relationship(back_populates="risk_assessments")


class ConversationHistory(Base):
    __tablename__ = "conversation_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    complaint_id: Mapped[str | None] = mapped_column(
        ForeignKey("complaints.id", ondelete="CASCADE"), index=True, nullable=True
    )
    # Session id groups messages before a complaint is persisted.
    session_id: Mapped[str] = mapped_column(String(64), index=True)

    role: Mapped[str] = mapped_column(String(20))  # user | assistant | system
    content: Mapped[str] = mapped_column(Text)
    message_type: Mapped[str] = mapped_column(String(40), default="chat")
    meta: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    complaint: Mapped["Complaint | None"] = relationship(
        back_populates="conversations"
    )
