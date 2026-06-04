from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.agents.state import AgentGraphState


@dataclass
class AgentDeps:
    rider_state_service: Any
    order_state_service: Any
    react_tool_service: Any
    risk_service: Any
    route_plan_service: Any
    sop_rag_service: Any
    exception_understanding_service: Any


def _trace(state: AgentGraphState, node: str) -> None:
    state.setdefault("node_trace", []).append(node)


def _trace_detail(state: AgentGraphState, node: str, detail: dict[str, Any]) -> None:
    state.setdefault("node_trace_details", []).append({"node": node, **detail})


def load_context_node(state: AgentGraphState, deps: AgentDeps) -> AgentGraphState:
    rider_id = state["rider_id"]
    rider_state = deps.rider_state_service.get_or_create(rider_id)
    orders = deps.order_state_service.get_active_orders(rider_id)
    state["rider_state"] = {
        "rider_id": rider_state.rider_id,
        "lat": rider_state.lat,
        "lng": rider_state.lng,
        "current_route_id": rider_state.current_route_id,
    }
    state["active_orders"] = [o.__dict__ for o in orders]
    _trace(state, "LoadContextNode")
    _trace_detail(state, "LoadContextNode", {"orders_count": len(orders)})
    return state


def react_tool_node(state: AgentGraphState, deps: AgentDeps) -> AgentGraphState:
    rider_id = state["rider_id"]
    rider_state = deps.rider_state_service.get_or_create(rider_id)
    orders = deps.order_state_service.get_active_orders(rider_id)
    state["tool_observations"] = deps.react_tool_service.collect_observations(rider_state, orders)
    _trace(state, "ReactToolNode")
    _trace_detail(
        state,
        "ReactToolNode",
        {
            "observed_orders": len(state["tool_observations"].get("active_orders", [])),
            "weather_condition": state["tool_observations"].get("weather", {}).get("condition", "unknown"),
        },
    )
    return state


def exception_understanding_node(state: AgentGraphState, deps: AgentDeps) -> AgentGraphState:
    event = state.get("event")
    understood = deps.exception_understanding_service.understand(event)
    if event:
        state["event"] = {
            **event,
            "event_type": understood["event_type"],
            "severity": understood["severity"],
            "need_replan": understood["need_replan"],
            "replan_strategy": understood["replan_strategy"],
        }
    else:
        state["event"] = None
    _trace(state, "ExceptionUnderstandingNode")
    _trace_detail(
        state,
        "ExceptionUnderstandingNode",
        {
            "severity": understood["severity"],
            "need_replan": understood["need_replan"],
            "strategy": understood["replan_strategy"],
            "delay_minutes": understood.get("delay_minutes"),
            "evidence": understood["evidence"],
        },
    )
    return state


def risk_check_node(state: AgentGraphState, deps: AgentDeps) -> AgentGraphState:
    rider_id = state["rider_id"]
    orders = deps.order_state_service.get_active_orders(rider_id)
    travel_time = state.get("tool_observations", {}).get("travel_time_minutes", {})
    state["risk_result"] = deps.risk_service.evaluate_orders(orders, travel_time)
    _trace(state, "RiskCheckNode")
    highest = state["risk_result"][0] if state["risk_result"] else {}
    _trace_detail(
        state,
        "RiskCheckNode",
        {"highest_risk_order": highest.get("order_id"), "highest_risk_level": highest.get("risk_level")},
    )
    return state


def replan_node(state: AgentGraphState, deps: AgentDeps) -> AgentGraphState:
    rider_id = state["rider_id"]
    orders = deps.order_state_service.get_active_orders(rider_id)
    tool_observations = state.get("tool_observations", {})
    event = state.get("event")
    if event and event.get("need_replan"):
        state["replan_result"] = deps.route_plan_service.replan(
            rider_id=rider_id,
            orders=orders,
            event_type=event["event_type"],
            event_message=event.get("message", ""),
            event_order_id=event.get("order_id"),
            tool_observations=tool_observations,
        )
    else:
        state["replan_result"] = deps.route_plan_service.plan(
            rider_id=rider_id,
            orders=orders,
            tool_observations=tool_observations,
        )
    _trace(state, "RePlanNode")
    _trace_detail(
        state,
        "RePlanNode",
        {
            "strategy": state.get("replan_result", {}).get("replan_strategy", "PLAN"),
            "steps_count": len(state.get("replan_result", {}).get("steps", [])),
        },
    )
    return state


def sop_rag_node(state: AgentGraphState, deps: AgentDeps) -> AgentGraphState:
    event = state.get("event")
    if event and event.get("event_type") in {"MERCHANT_DELAYED", "USER_UNREACHABLE", "USER_ADDRESS_CHANGED"}:
        state["sop_context"] = deps.sop_rag_service.search_sop(event["event_type"], event.get("message", ""))
    else:
        state["sop_context"] = ""
    _trace(state, "SOPRAGNode")
    _trace_detail(state, "SOPRAGNode", {"sop_used": bool(state.get("sop_context"))})
    return state


def suggestion_node(state: AgentGraphState, deps: AgentDeps) -> AgentGraphState:
    result = state.get("replan_result", {})
    state["decision"] = {
        "next_action": result.get("next_action", ""),
        "decision_reason": result.get("decision_reason", ""),
        "sop_context": state.get("sop_context", ""),
    }
    _trace(state, "GenerateSuggestionNode")
    _trace_detail(
        state,
        "GenerateSuggestionNode",
        {
            "next_action": state["decision"]["next_action"],
            "has_sop_context": bool(state["decision"]["sop_context"]),
        },
    )
    return state


def push_result_node(state: AgentGraphState, deps: AgentDeps) -> AgentGraphState:
    output = dict(state.get("replan_result", {}))
    dec = state.get("decision") or {}
    for key in ("next_action", "decision_reason"):
        if dec.get(key) and not output.get(key):
            output[key] = dec[key]
    output["node_trace"] = state.get("node_trace", [])
    output["node_trace_details"] = state.get("node_trace_details", [])
    if state.get("sop_context"):
        output["sop_context"] = state["sop_context"]
    state["output"] = output
    _trace(state, "PushResultNode")
    return state
