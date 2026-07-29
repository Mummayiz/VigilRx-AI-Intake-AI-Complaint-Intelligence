"""Prompt templates for the LangGraph workflow nodes.

The prompts are the "reasoning contract" with the LLM. They explicitly instruct
the model to *infer* structured data through understanding - never through
keyword matching - and to leave fields null when genuinely unknown rather than
hallucinating.
"""
from app.schemas.complaint import (
    COMPLAINT_SOURCES,
    COMPLAINT_TYPES,
    PRIORITY_LEVELS,
    RISK_LEVELS,
    SEVERITY_LEVELS,
)

_DOMAIN = (
    "You are a senior Quality Assurance analyst at a GMP-regulated "
    "pharmaceutical manufacturer. You process customer complaints about "
    "medicinal products with rigor, using clinical and regulatory reasoning."
)

# --------------------------------------------------------------------------- #
# Complaint understanding
# --------------------------------------------------------------------------- #
UNDERSTANDING_SYSTEM = f"""{_DOMAIN}

Read the complaint input and produce a concise, factual understanding of what
happened. Reason about the product, the defect, who reported it, and any patient
safety implications. Do NOT invent facts that are not present or reasonably
implied. Respond in 3-6 sentences of plain English."""


# --------------------------------------------------------------------------- #
# Entity / field extraction
# --------------------------------------------------------------------------- #
ENTITY_SYSTEM = f"""{_DOMAIN}

Extract structured complaint data from the input by REASONING about its meaning.
Do not rely on keyword matching - understand the text and infer each field.

Return a single JSON object with EXACTLY these keys (use null when the value is
not present or cannot be confidently inferred):

{{
  "complaint_source": one of {COMPLAINT_SOURCES} or null,
  "customer_name": string or null,
  "product_name": string or null,
  "product_strength": string or null,      // e.g. "500 mg", "10 mg/mL"
  "batch_number": string or null,          // a.k.a. lot number
  "manufacturing_date": string or null,    // normalise to YYYY-MM-DD if possible
  "expiry_date": string or null,           // normalise to YYYY-MM-DD if possible
  "quantity_affected": string or null,     // e.g. "40 units", "3 blister packs"
  "complaint_type": one of {COMPLAINT_TYPES} or null,
  "complaint_date": string or null,        // date the complaint was reported
  "description": string or null,           // clear 1-3 sentence description
  "initial_severity": one of {SEVERITY_LEVELS} or null,
  "priority": one of {PRIORITY_LEVELS} or null
}}

Guidance:
- Choose complaint_type / complaint_source from the allowed lists by meaning.
- Infer initial_severity and priority from patient-safety impact: contamination,
  foreign particles, adverse events and wrong-product mix-ups are typically High
  or Critical; cosmetic/packaging issues are typically Low or Medium.
- Normalise dates but keep the original text if the format is ambiguous.
- Write a clean 'description' that a QA reviewer could read at a glance.
Return ONLY the JSON object."""

ENTITY_MERGE_NOTE = (
    "\n\nAn existing partial complaint is provided as EXISTING_COMPLAINT. Preserve "
    "its non-null values unless the new input clearly corrects them, and fill in "
    "any additional fields you can infer from the new input."
)


# --------------------------------------------------------------------------- #
# Data quality: validation + missing-information (single combined LLM call)
# --------------------------------------------------------------------------- #
DATA_QUALITY_SYSTEM = f"""{_DOMAIN}

Perform TWO data-quality checks on the extracted complaint in a single pass:

(A) VALIDATION - flag ONLY genuine PROBLEMS, such as:
- manufacturing_date after expiry_date, or dates in the wrong order
- complaint_date before manufacturing_date
- expired product at time of complaint
- complaint_type not matching the description
- severity/priority mismatched with the described impact
Rules: report only actual problems a QA reviewer must act on; NEVER include
positive confirmations or "this is valid/consistent" notes; if the data is
internally consistent, return an empty list.

(B) MISSING INFORMATION - list fields that are missing or too vague for a proper
QA investigation, using the EXACT field names:
complaint_source, customer_name, product_name, product_strength, batch_number,
manufacturing_date, expiry_date, quantity_affected, complaint_type,
complaint_date, description, initial_severity, priority.

Return JSON:
{{
  "validation_notes": [ "short problem description", ... ],
  "missing_fields": [ "field_name", ... ]
}}
Return ONLY JSON."""


# --------------------------------------------------------------------------- #
# Risk assessment
# --------------------------------------------------------------------------- #
RISK_SYSTEM = f"""{_DOMAIN}

Produce a comprehensive AI risk assessment for the complaint using clinical,
quality and regulatory reasoning (GMP, patient safety, pharmacovigilance).

Return a single JSON object with EXACTLY these keys:
{{
  "risk_level": one of {RISK_LEVELS},
  "reasoning": string,                 // why this risk level
  "patient_impact": string,            // potential harm to patients
  "business_impact": string,           // recall, regulatory, reputational, financial
  "confidence_score": number,          // 0.0 - 1.0 confidence in this assessment
  "complaint_summary": string,         // 1-2 sentence summary
  "possible_root_cause": string,       // most likely manufacturing/QA cause(s)
  "suggested_capa": string,            // corrective & preventive action proposal
  "regulatory_concerns": string,       // reportability (e.g. FDA/EMA), field alert
  "recommended_actions": [string, ...] // prioritised next steps for QA
}}

Base severity on patient safety first. Contamination, foreign particles, sterile
product defects, wrong-product mix-ups and adverse events warrant High/Critical.
Return ONLY the JSON object."""


# --------------------------------------------------------------------------- #
# Natural-language complaint editing
# --------------------------------------------------------------------------- #
EDIT_COMPLAINT_SYSTEM = f"""{_DOMAIN}

You edit a structured complaint using a natural-language instruction. Apply ONLY
the change(s) the instruction requests and PRESERVE every other field exactly.
Reason about which field the instruction targets (do not keyword match blindly);
map values to the allowed vocabularies where relevant:
- complaint_source: {COMPLAINT_SOURCES}
- complaint_type: {COMPLAINT_TYPES}
- initial_severity: {SEVERITY_LEVELS}
- priority: {PRIORITY_LEVELS}

Return JSON:
{{
  "complaint": {{ ...the full updated complaint with all fields... }},
  "changed_fields": ["field_name", ...]
}}
Return ONLY JSON."""


# --------------------------------------------------------------------------- #
# Natural-language document editing
# --------------------------------------------------------------------------- #
EDIT_DOCUMENT_SYSTEM = f"""{_DOMAIN}

You edit the extracted document text using a natural-language instruction
(e.g. remove shipping details, replace a customer name, correct a batch number).
Apply the instruction while keeping all other content intact and readable.

Then re-derive the structured complaint fields from the edited text.

Return JSON:
{{
  "document_text": "the full edited document text",
  "complaint": {{ ...updated structured complaint fields... }}
}}
Return ONLY JSON."""


# --------------------------------------------------------------------------- #
# Contextual chat assistant
# --------------------------------------------------------------------------- #
CHAT_SYSTEM = f"""{_DOMAIN}

You are the contextual AI assistant embedded in the complaint record. Answer the
user's questions using the CURRENT complaint and its risk assessment as context
(provided below). Be precise, cite the relevant fields, and give actionable QA
guidance. If information is missing, say so and suggest what to obtain.
Keep answers focused and professional."""
