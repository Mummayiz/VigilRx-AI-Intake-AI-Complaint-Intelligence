"""Deterministic fake LLM for tests.

Routes on distinctive substrings of each node's system prompt and returns canned,
schema-shaped responses. This lets the full LangGraph workflow and every API
endpoint run in CI with no Groq key and no network access.
"""
from __future__ import annotations

import json
import re
from typing import Any

# A complete, realistic extraction result (the Amoxicillin foreign-particle case).
CANNED_COMPLAINT: dict[str, Any] = {
    "complaint_source": "Hospital",
    "customer_name": "Apollo Hospital",
    "product_name": "Amoxicillin Injection",
    "product_strength": "500 mg",
    "batch_number": "AMX-2024-0847",
    "manufacturing_date": "2024-03-12",
    "expiry_date": "2026-03-31",
    "quantity_affected": "40 vials",
    "complaint_type": "Foreign Particle",
    "complaint_date": "2026-07-22",
    "description": "Visible black particulate matter observed inside 40 sterile "
    "Amoxicillin 500 mg injection vials before administration.",
    "initial_severity": "Critical",
    "priority": "Urgent",
}

CANNED_RISK: dict[str, Any] = {
    "risk_level": "Critical",
    "reasoning": "Foreign particulate in a sterile injectable poses a direct "
    "route-of-administration hazard.",
    "patient_impact": "Potential for embolism, infection or severe adverse events "
    "if administered intravenously.",
    "business_impact": "Likely batch recall, regulatory field alert and "
    "reputational exposure.",
    "confidence_score": 0.92,
    "complaint_summary": "Black particulate matter found in 40 sterile Amoxicillin "
    "injection vials from batch AMX-2024-0847.",
    "possible_root_cause": "Container closure integrity failure or contamination "
    "during aseptic fill/finish.",
    "suggested_capa": "Quarantine batch, inspect fill line, review environmental "
    "monitoring, and validate particulate inspection controls.",
    "regulatory_concerns": "Reportable to regulators; evaluate field alert / recall "
    "obligations for a sterile product defect.",
    "recommended_actions": [
        "Quarantine batch AMX-2024-0847 immediately.",
        "Initiate a formal deviation and root-cause investigation.",
        "Assess recall scope and regulatory reportability.",
    ],
}


def _extract_current_complaint(user: str) -> dict[str, Any]:
    """Pull the CURRENT COMPLAINT JSON block out of an edit prompt."""
    match = re.search(r"CURRENT COMPLAINT:\n(\{.*?\})\n\n", user, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    return dict(CANNED_COMPLAINT)


class FakeLLM:
    """Drop-in replacement for the LLMClient singleton's public methods."""

    def complete_json(self, system: str, user: str, **_: Any) -> dict[str, Any]:
        if "edit a structured complaint" in system:
            current = _extract_current_complaint(user)
            updated = dict(current)
            updated["initial_severity"] = "High"  # simulate the requested change
            return {"complaint": updated, "changed_fields": ["initial_severity"]}

        if "edit the extracted document" in system:
            return {
                "document_text": "Amoxicillin Injection complaint (shipping details removed).",
                "complaint": dict(CANNED_COMPLAINT),
            }

        if "Extract structured complaint data" in system:
            return dict(CANNED_COMPLAINT)

        if "Perform TWO data-quality checks" in system:
            return {"validation_notes": [], "missing_fields": []}

        if "comprehensive AI risk assessment" in system:
            return dict(CANNED_RISK)

        return {}

    def complete_text(self, system: str, user: str, **_: Any) -> str:
        if "contextual AI assistant" in system:
            return "This is rated Critical because sterile injectables with foreign "
        if "factual understanding" in system:
            return "Apollo Hospital reported black particulate matter in 40 sterile "
        return "OK"
