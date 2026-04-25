"""
LangGraph Orchestrator.

Defines the multi-agent state graph:
  QueryParser → ACLEDApi → Analyst → Synthesizer

Error edges short-circuit to an error node that returns a user-friendly message.
"""
from __future__ import annotations

from typing import Any, TypedDict

import pandas as pd
from langgraph.graph import StateGraph, END

from agents.query_parser import parse_query
from agents.acled_api import fetch_data
from agents.analyst import analyse
from agents.synthesizer import synthesize
from logger.logger import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Shared state schema
# ---------------------------------------------------------------------------

class GraphState(TypedDict, total=False):
    question: str                   # Original user question
    query_params: dict[str, Any]    # Output of QueryParser
    raw_df: pd.DataFrame            # Output of ACLEDApiAgent
    analysis: dict[str, Any]        # Output of Analyst
    answer: str                     # Final answer text (Synthesizer output)
    error: str                      # Non-empty if a node raised an exception


# ---------------------------------------------------------------------------
# Node functions
# ---------------------------------------------------------------------------

def node_query_parser(state: GraphState) -> GraphState:
    logger.info("[Graph] node_query_parser start")
    try:
        params = parse_query(state["question"])
        return {**state, "query_params": params, "error": ""}
    except Exception as exc:
        logger.error("[Graph] node_query_parser failed: %s", exc)
        return {**state, "error": str(exc)}


def node_acled_api(state: GraphState) -> GraphState:
    logger.info("[Graph] node_acled_api start")
    try:
        df = fetch_data(state["query_params"])
        return {**state, "raw_df": df, "error": ""}
    except Exception as exc:
        logger.error("[Graph] node_acled_api failed: %s", exc)
        return {**state, "error": str(exc)}


def node_analyst(state: GraphState) -> GraphState:
    logger.info("[Graph] node_analyst start")
    try:
        result = analyse(state["raw_df"], state["query_params"])
        return {**state, "analysis": result, "error": ""}
    except Exception as exc:
        logger.error("[Graph] node_analyst failed: %s", exc)
        return {**state, "error": str(exc)}


def node_synthesizer(state: GraphState) -> GraphState:
    logger.info("[Graph] node_synthesizer start")
    try:
        answer = synthesize(state["question"], state["analysis"])
        return {**state, "answer": answer, "error": ""}
    except Exception as exc:
        logger.error("[Graph] node_synthesizer failed: %s", exc)
        return {**state, "error": str(exc)}


def node_error(state: GraphState) -> GraphState:
    """Format a user-facing error message."""
    msg = state.get("error", "Unknown error")
    logger.error("[Graph] error node triggered: %s", msg)
    answer = (
        f"⚠️ An error occurred while processing your request:\n\n"
        f"```\n{msg}\n```\n\n"
        "Please check your credentials, refine your question, or try again."
    )
    return {**state, "answer": answer}


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------

def _route_after_node(state: GraphState) -> str:
    """Route to 'error' if error is set, otherwise to the next_node key."""
    if state.get("error"):
        return "error"
    return "continue"


# ---------------------------------------------------------------------------
# Graph builder
# ---------------------------------------------------------------------------

def build_graph() -> StateGraph:
    graph = StateGraph(GraphState)

    graph.add_node("query_parser", node_query_parser)
    graph.add_node("acled_api", node_acled_api)
    graph.add_node("analyst", node_analyst)
    graph.add_node("synthesizer", node_synthesizer)
    graph.add_node("error", node_error)

    graph.set_entry_point("query_parser")

    # Conditional edges — each node routes to the next or falls to error
    graph.add_conditional_edges(
        "query_parser",
        _route_after_node,
        {"continue": "acled_api", "error": "error"},
    )
    graph.add_conditional_edges(
        "acled_api",
        _route_after_node,
        {"continue": "analyst", "error": "error"},
    )
    graph.add_conditional_edges(
        "analyst",
        _route_after_node,
        {"continue": "synthesizer", "error": "error"},
    )
    graph.add_edge("synthesizer", END)
    graph.add_edge("error", END)

    return graph


def run_pipeline(question: str) -> dict[str, Any]:
    """
    Run the full multi-agent pipeline for a given question.

    Parameters
    ----------
    question:
        Natural language question about ACLED data.

    Returns
    -------
    Final GraphState dict containing at minimum ``answer`` and ``analysis``.
    """
    logger.info("[Graph] run_pipeline: %s", question[:120])
    graph = build_graph()
    app = graph.compile()
    initial_state: GraphState = {"question": question, "error": ""}
    final_state = app.invoke(initial_state)
    logger.info("[Graph] run_pipeline complete")
    return final_state
