from __future__ import annotations

from app.agents.nodes import (
    AgentDeps,
    exception_understanding_node,
    load_context_node,
    push_result_node,
    react_tool_node,
    replan_node,
    risk_check_node,
    sop_rag_node,
    suggestion_node,
)
from app.agents.state import AgentGraphState


class RiderExecutionGraph:
    """LangGraph-style node pipeline (phase MVP sequential executor)."""

    def __init__(self, deps: AgentDeps) -> None:
        self._deps = deps

    def run(self, rider_id: str, event: dict | None = None) -> dict:
        state: AgentGraphState = {
            "rider_id": rider_id,
            "event": event,
            "node_trace": [],
            "node_trace_details": [],
        }
        state = load_context_node(state, self._deps)
        state = react_tool_node(state, self._deps)
        state = exception_understanding_node(state, self._deps)
        state = risk_check_node(state, self._deps)
        state = replan_node(state, self._deps)
        state = sop_rag_node(state, self._deps)
        state = suggestion_node(state, self._deps)
        state = push_result_node(state, self._deps)
        return state["output"]
