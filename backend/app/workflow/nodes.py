"""LangGraph node implementations.

Each node is a pure-ish function: it reads the workflow state, performs one unit
of LLM reasoning (or normalisation), and returns the subset of state it changed.
The eight nodes map directly to the required pipeline:

  1. input_node
  2. document_extraction_node
  3. complaint_understanding_node
  4. entity_extraction_node
  5. validation_node
  6. missing_information_node
  7. risk_assessment_node
  8. response_formatter_node
"""
from __future__ import annotations

import json

from app.schemas.complaint import ComplaintData
from app.services.llm import llm_client
from app.utils.logger import get_logger
from app.workflow import prompts
from app.workflow.state import ComplaintWorkflowState

logger = get_logger(__name__)

_FIELD_LABELS = {
    "complaint_source": "Complaint Source",
    "customer_name": "Customer Name",
    "product_name": "Product Name",
    "product_strength": "Product Strength/Variant",
    "batch_number": "Batch Number",
    "manufacturing_date": "Manufacturing Date",
    "expiry_date": "Expiry Date",
    "quantity_affected": "Quantity Affected",
    "complaint_type": "Complaint Type",
    "complaint_date": "Complaint Date",
    "description": "Description",
    "initial_severity": "Initial Severity",
    "priority": "Priority",
}


# --------------------------------------------------------------------------- #
# 1. Input node
# --------------------------------------------------------------------------- #
def input_node(state: ComplaintWorkflowState) -> ComplaintWorkflowState:
    """Normalise inputs and decide the input type."""
    raw = (state.get("raw_input") or "").strip()
    doc = (state.get("document_text") or "").strip()
    input_type = "document" if doc else "text"
    logger.info("input_node: type=%s raw_len=%d doc_len=%d", input_type, len(raw), len(doc))
    return {
        "input_type": input_type,
        "errors": [],
        "validation_notes": [],
        "missing_fields": [],
    }


# --------------------------------------------------------------------------- #
# 2. Document extraction node
# --------------------------------------------------------------------------- #
def document_extraction_node(state: ComplaintWorkflowState) -> ComplaintWorkflowState:
    """Combine raw text + already-extracted document text into one corpus.

    Actual byte-level extraction happens in the upload endpoint (so progress can
    be streamed to the UI); this node consolidates whatever text is available so
    downstream reasoning has a single source.
    """
    parts = []
    if state.get("document_text"):
        parts.append(state["document_text"])
    if state.get("raw_input"):
        parts.append(state["raw_input"])
    combined = "\n\n".join(p for p in parts if p).strip()
    logger.info("document_extraction_node: combined_len=%d", len(combined))
    return {"combined_text": combined}


# --------------------------------------------------------------------------- #
# 3. Complaint understanding node
# --------------------------------------------------------------------------- #
def complaint_understanding_node(
    state: ComplaintWorkflowState,
) -> ComplaintWorkflowState:
    text = state.get("combined_text", "")
    if not text:
        return {"understanding": "", "errors": ["No input text to analyse."]}
    understanding = llm_client.complete_text(
        prompts.UNDERSTANDING_SYSTEM, f"COMPLAINT INPUT:\n{text}"
    )
    logger.info("complaint_understanding_node: produced %d chars", len(understanding))
    return {"understanding": understanding}


# --------------------------------------------------------------------------- #
# 4. Entity extraction node
# --------------------------------------------------------------------------- #
def entity_extraction_node(state: ComplaintWorkflowState) -> ComplaintWorkflowState:
    text = state.get("combined_text", "")
    understanding = state.get("understanding", "")
    existing = state.get("existing_complaint")

    system = prompts.ENTITY_SYSTEM
    user = f"UNDERSTANDING:\n{understanding}\n\nCOMPLAINT INPUT:\n{text}"
    if existing:
        system += prompts.ENTITY_MERGE_NOTE
        user += f"\n\nEXISTING_COMPLAINT:\n{json.dumps(existing, indent=2)}"

    data = llm_client.complete_json(system, user)
    # Coerce through the schema to guarantee shape and drop unexpected keys.
    complaint = ComplaintData(**{k: data.get(k) for k in ComplaintData.model_fields})
    logger.info("entity_extraction_node: extracted fields")
    return {"complaint_data": complaint.model_dump()}


# --------------------------------------------------------------------------- #
# 5. Validation node
# --------------------------------------------------------------------------- #
def validation_node(state: ComplaintWorkflowState) -> ComplaintWorkflowState:
    """Run validation AND missing-information reasoning in one LLM call.

    Both data-quality checks are produced together to minimise LLM round-trips
    (easing rate limits). The missing-information node (6) consumes the cached
    ``llm_missing_fields`` rather than making a second call.
    """
    complaint = state.get("complaint_data", {})
    if not complaint:
        return {"validation_notes": [], "llm_missing_fields": []}
    try:
        result = llm_client.complete_json(
            prompts.DATA_QUALITY_SYSTEM,
            f"COMPLAINT DATA:\n{json.dumps(complaint, indent=2)}",
        )
        notes = result.get("validation_notes", []) or []
        llm_missing = result.get("missing_fields", []) or []
    except Exception as exc:  # noqa: BLE001 - data-quality checks are best-effort
        logger.warning("validation_node failed: %s", exc)
        notes, llm_missing = [], []
    return {"validation_notes": notes, "llm_missing_fields": llm_missing}


# --------------------------------------------------------------------------- #
# 6. Missing information detection node
# --------------------------------------------------------------------------- #
def missing_information_node(state: ComplaintWorkflowState) -> ComplaintWorkflowState:
    """Combine deterministic (empty-field) detection with the LLM's reasoning.

    No LLM call here - it reuses ``llm_missing_fields`` cached by the validation
    node and unions it with the deterministic baseline.
    """
    complaint = state.get("complaint_data", {})
    baseline = [k for k, v in complaint.items() if not v]
    llm_missing = state.get("llm_missing_fields", []) or []
    missing = sorted({*baseline, *llm_missing} & set(_FIELD_LABELS.keys()))
    return {"missing_fields": missing}


# --------------------------------------------------------------------------- #
# 7. Risk assessment node
# --------------------------------------------------------------------------- #
def risk_assessment_node(state: ComplaintWorkflowState) -> ComplaintWorkflowState:
    complaint = state.get("complaint_data", {})
    understanding = state.get("understanding", "")
    user = (
        f"UNDERSTANDING:\n{understanding}\n\n"
        f"COMPLAINT DATA:\n{json.dumps(complaint, indent=2)}"
    )
    result = llm_client.complete_json(prompts.RISK_SYSTEM, user)

    # Normalise recommended_actions to a list of strings.
    actions = result.get("recommended_actions")
    if isinstance(actions, str):
        actions = [actions]
    result["recommended_actions"] = actions or []

    # Clamp confidence score.
    score = result.get("confidence_score")
    if isinstance(score, (int, float)):
        result["confidence_score"] = max(0.0, min(1.0, float(score)))
    logger.info("risk_assessment_node: level=%s", result.get("risk_level"))
    return {"risk_assessment": result}


# --------------------------------------------------------------------------- #
# 8. Response formatter node
# --------------------------------------------------------------------------- #
def response_formatter_node(state: ComplaintWorkflowState) -> ComplaintWorkflowState:
    """Assemble a friendly chat message summarising the workflow outcome."""
    complaint = state.get("complaint_data", {})
    risk = state.get("risk_assessment", {})
    missing = state.get("missing_fields", [])

    lines = ["I've analysed the complaint and populated the form."]
    if complaint.get("product_name"):
        lines.append(f"**Product:** {complaint['product_name']}"
                     + (f" ({complaint['product_strength']})"
                        if complaint.get("product_strength") else ""))
    if complaint.get("complaint_type"):
        lines.append(f"**Type:** {complaint['complaint_type']}")
    if risk.get("risk_level"):
        conf = risk.get("confidence_score")
        conf_txt = f" · {round(conf * 100)}% confidence" if isinstance(conf, (int, float)) else ""
        lines.append(f"**Risk level:** {risk['risk_level']}{conf_txt}")
    if missing:
        labels = ", ".join(_FIELD_LABELS.get(m, m) for m in missing)
        lines.append(f"⚠️ Missing / needs review: {labels}")

    message = "\n\n".join(lines)
    return {"assistant_message": message}
