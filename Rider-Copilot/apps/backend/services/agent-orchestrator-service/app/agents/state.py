from __future__ import annotations

from typing import Any, TypedDict


class AgentGraphState(TypedDict, total=False):
    rider_id: str
    event: dict[str, Any] | None
    rider_state: dict[str, Any]
    active_orders: list[dict[str, Any]]
    tool_observations: dict[str, Any]
    risk_result: list[dict[str, Any]]
    replan_result: dict[str, Any]
    sop_context: str
    decision: dict[str, Any]
    output: dict[str, Any]
    node_trace: list[str]
    node_trace_details: list[dict[str, Any]]
