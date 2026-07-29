"""Shared state object for the LangGraph complaint-intake workflow.

Every node receives and returns (a partial of) this typed dict. LangGraph merges
returned partials into the running state, so nodes only return the keys they
change.
"""
from __future__ import annotations

from typing import Any, List, Optional, TypedDict


class ComplaintWorkflowState(TypedDict, total=False):
    # --- Inputs ---
    raw_input: str  # natural-language text pasted / typed by the user
    document_text: str  # text already extracted from an uploaded document
    input_type: str  # "text" | "document"
    source_document_name: Optional[str]
    existing_complaint: Optional[dict]  # merge target when refining a complaint

    # --- Intermediate reasoning ---
    combined_text: str  # normalised text the LLM reasons over
    understanding: str  # LLM's natural-language understanding of the complaint

    # --- Structured outputs ---
    complaint_data: dict  # the populated form fields
    validation_notes: List[str]  # data-quality / consistency notes
    llm_missing_fields: List[str]  # missing fields as reasoned by the LLM (cached)
    missing_fields: List[str]  # final missing fields (LLM ∪ deterministic baseline)
    risk_assessment: dict  # full AI risk assessment

    # --- Final formatted response ---
    assistant_message: str  # human-friendly summary shown in the chat panel
    errors: List[str]
