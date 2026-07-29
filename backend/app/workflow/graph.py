"""LangGraph assembly for the complaint-intake pipeline.

Builds a linear StateGraph over the eight nodes and compiles it once at import
time. The compiled graph is invoked by the service layer with an initial state.

    input -> document_extraction -> complaint_understanding -> entity_extraction
          -> validation -> missing_information -> risk_assessment
          -> response_formatter -> END
"""
from __future__ import annotations

from functools import lru_cache

from langgraph.graph import END, StateGraph

from app.utils.logger import get_logger
from app.workflow import nodes
from app.workflow.state import ComplaintWorkflowState

logger = get_logger(__name__)


def build_graph():
    """Construct and compile the complaint-intake StateGraph."""
    graph = StateGraph(ComplaintWorkflowState)

    graph.add_node("input", nodes.input_node)
    graph.add_node("document_extraction", nodes.document_extraction_node)
    graph.add_node("complaint_understanding", nodes.complaint_understanding_node)
    graph.add_node("entity_extraction", nodes.entity_extraction_node)
    graph.add_node("validation", nodes.validation_node)
    graph.add_node("missing_information", nodes.missing_information_node)
    # Node id must not collide with the "risk_assessment" state key.
    graph.add_node("assess_risk", nodes.risk_assessment_node)
    graph.add_node("response_formatter", nodes.response_formatter_node)

    graph.set_entry_point("input")
    graph.add_edge("input", "document_extraction")
    graph.add_edge("document_extraction", "complaint_understanding")
    graph.add_edge("complaint_understanding", "entity_extraction")
    graph.add_edge("entity_extraction", "validation")
    graph.add_edge("validation", "missing_information")
    graph.add_edge("missing_information", "assess_risk")
    graph.add_edge("assess_risk", "response_formatter")
    graph.add_edge("response_formatter", END)

    compiled = graph.compile()
    logger.info("Complaint intake LangGraph compiled (8 nodes).")
    return compiled


@lru_cache
def get_workflow():
    """Return the singleton compiled workflow."""
    return build_graph()
