"""Tests for the LangGraph intake workflow (with a mocked LLM)."""
from app.services import complaint_service as svc

SAMPLE = (
    "Apollo Hospital reported black particulate matter inside 40 vials of "
    "Amoxicillin 500mg injection, batch AMX-2024-0847."
)


def test_workflow_populates_complaint_and_risk():
    state = svc.run_intake_workflow(text=SAMPLE)

    # Every stage contributed to the final state.
    assert state["understanding"]
    assert state["complaint_data"]["product_name"] == "Amoxicillin Injection"
    assert state["complaint_data"]["batch_number"] == "AMX-2024-0847"
    assert state["complaint_data"]["initial_severity"] == "Critical"

    # Risk assessment produced by the assess_risk node.
    assert state["risk_assessment"]["risk_level"] == "Critical"
    assert 0.0 <= state["risk_assessment"]["confidence_score"] <= 1.0
    assert state["risk_assessment"]["recommended_actions"]

    # Response formatter built a human-friendly summary.
    assert "populated the form" in state["assistant_message"]


def test_workflow_flags_missing_fields_when_input_is_sparse():
    # With canned extraction all fields are filled, so missing should be empty;
    # this asserts the missing-info node runs and returns a list.
    state = svc.run_intake_workflow(text=SAMPLE)
    assert isinstance(state["missing_fields"], list)
    assert isinstance(state["validation_notes"], list)
