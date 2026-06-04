from __future__ import annotations

import math
from datetime import UTC, datetime
from uuid import uuid4

from app.agents.graph import RiderExecutionGraph
from app.agents.nodes import AgentDeps
from app.observability.langfuse_tracer import flush_rider_decision_trace
from app.services.events.exception_service import ExceptionService
from app.services.events.exception_kb_service import ExceptionKnowledgeBaseService
from app.services.events.exception_understanding_service import ExceptionUnderstandingService
from app.services.planning.risk_service import RiskService
from app.services.planning.route_plan_service import RoutePlanService
from app.services.rag.sop_rag_service import SopRagService
from app.services.react.react_tool_service import ReactToolService
from app.services.state.order_state_service import OrderStateService
from app.services.state.rider_state_service import RiderStateService


class RiderCopilotService:
    """Rider Copilot orchestrator using modular domain services."""

    def __init__(self) -> None:
        self.rider_state_service = RiderStateService()
        self.order_state_service = OrderStateService()
        self.risk_service = RiskService()
        self.route_plan_service = RoutePlanService(self.risk_service)
        self.exception_service = ExceptionService()
        self.exception_kb_service = ExceptionKnowledgeBaseService()
        self.exception_understanding_service = ExceptionUnderstandingService()
        self.sop_rag_service = SopRagService()
        self.react_tool_service = ReactToolService()
        self.execution_graph = RiderExecutionGraph(
            AgentDeps(
                rider_state_service=self.rider_state_service,
                order_state_service=self.order_state_service,
                react_tool_service=self.react_tool_service,
                risk_service=self.risk_service,
                route_plan_service=self.route_plan_service,
                sop_rag_service=self.sop_rag_service,
                exception_understanding_service=self.exception_understanding_service,
            )
        )

        self.rider_state_service.get_or_create("rider_001")
        self.order_state_service.seed_orders()
        self._suggestion_feedbacks: list[dict] = []

    def get_tasks(self, rider_id: str) -> dict:
        payload = self.order_state_service.get_tasks_payload(rider_id)
        orders = self.order_state_service.get_active_orders(rider_id)
        eta_by_order = {
            o.order_id: max(5, min(45, o.estimated_ready_in_minutes + 8)) for o in orders
        }
        risks = self.risk_service.evaluate_orders(orders, eta_by_order)
        risk_by = {r["order_id"]: r["risk_level"] for r in risks}
        for row in payload["orders"]:
            row["risk_level"] = risk_by.get(row["order_id"], "low")
        recent_events = self.exception_service.get_recent_events(rider_id, limit=3)
        payload["recent_events"] = [
            {
                "event_id": e.event_id,
                "event_type": e.event_type,
                "order_id": e.order_id,
                "severity": e.severity,
                "recommended_strategy": e.recommended_strategy,
                "delay_minutes": e.delay_minutes,
                "message": e.message,
                "created_at": e.created_at.isoformat(),
            }
            for e in recent_events
        ]
        recent_feedbacks = [f for f in reversed(self._suggestion_feedbacks) if f["rider_id"] == rider_id][:3]
        payload["recent_feedbacks"] = list(reversed(recent_feedbacks))
        return payload

    def update_location(self, rider_id: str, lat: float, lng: float) -> dict:
        return self.rider_state_service.update_location(rider_id, lat, lng)

    def plan_route(self, rider_id: str) -> dict:
        result = self.execution_graph.run(rider_id=rider_id, event=None)
        self.rider_state_service.set_current_route(rider_id, result["route_id"])
        flush_rider_decision_trace(
            rider_id=rider_id,
            trace_name="rider-route-plan",
            input_data={"event": None},
            output_summary=result,
        )
        return result

    @staticmethod
    def _boost_confidence_with_history(base_confidence: float, historical: dict | None) -> float:
        if not historical:
            return round(base_confidence, 3)
        hit_count = int(historical.get("hit_count") or 0)
        similarity = float(historical.get("similarity") or 0.0)
        if hit_count <= 1:
            return round(base_confidence, 3)
        # Repeated hits and high similarity should increase trust gradually.
        boost = min(0.22, 0.03 * math.log2(hit_count + 1) + 0.08 * max(0.0, similarity - 0.5))
        return round(min(0.99, base_confidence + boost), 3)

    def report_event(self, rider_id: str, order_id: str, event_type: str, message: str) -> dict:
        understood = self.exception_understanding_service.understand(
            {"event_type": event_type, "message": message, "order_id": order_id}
        )
        normalized_type = str(understood.get("event_type") or event_type)
        result = self.exception_service.report(rider_id, order_id, normalized_type, message)
        self.exception_service.enrich_event(
            result["event_id"],
            severity=understood["severity"],
            recommended_strategy=understood["replan_strategy"],
            delay_minutes=understood.get("delay_minutes"),
            understanding_evidence=understood["evidence"],
        )
        result["original_event_type"] = event_type
        result["resolved_event_type"] = normalized_type
        base_confidence = float(understood.get("confidence") or 0.0)
        result["recognition_confidence"] = base_confidence
        result["recognized_from_custom"] = bool(understood.get("recognized_from_custom", False))
        result["candidate_scores"] = understood.get("candidate_scores", [])
        result["severity"] = understood["severity"]
        result["recommended_strategy"] = understood["replan_strategy"]
        result["delay_minutes"] = understood.get("delay_minutes")
        result["understanding_evidence"] = understood["evidence"]
        self.exception_kb_service.ingest(
            rider_id=rider_id,
            event_type=normalized_type,
            message=message,
            severity=result["severity"],
            recommended_strategy=result["recommended_strategy"],
            delay_minutes=result["delay_minutes"],
        )
        historical = self.exception_kb_service.recall(
            rider_id=rider_id,
            event_type=normalized_type,
            message=message,
        )
        if historical:
            result["historical_context"] = historical
            boosted = self._boost_confidence_with_history(base_confidence, historical)
            result["recognition_confidence"] = boosted
            if boosted > base_confidence:
                result["understanding_evidence"] = [
                    *result["understanding_evidence"],
                    (
                        f"historical_confidence_boost="
                        f"{base_confidence:.3f}->{boosted:.3f}"
                        f"(hit_count={historical.get('hit_count', 1)},similarity={historical.get('similarity', 0)})"
                    ),
                ]
        if result.get("need_sop"):
            result["sop_context"] = self.sop_rag_service.search_sop(normalized_type, message, historical)
        return result

    def replan(self, rider_id: str, event_id: str) -> dict:
        event = self.exception_service.get_event(event_id)
        historical = self.exception_kb_service.recall(
            rider_id=rider_id,
            event_type=event.event_type,
            message=event.message,
        )
        result = self.execution_graph.run(
            rider_id=rider_id,
            event={
                "event_type": event.event_type,
                "message": event.message,
                "order_id": event.order_id,
            },
        )
        result["trigger_event"] = {
            "event_id": event.event_id,
            "event_type": event.event_type,
            "order_id": event.order_id,
            "message": event.message,
            "severity": event.severity,
            "recommended_strategy": event.recommended_strategy,
            "delay_minutes": event.delay_minutes,
            "understanding_evidence": event.understanding_evidence,
            "created_at": event.created_at.isoformat(),
            "historical_context": historical or {},
        }
        self.rider_state_service.set_current_route(rider_id, result["route_id"])
        flush_rider_decision_trace(
            rider_id=rider_id,
            trace_name="rider-route-replan",
            input_data={
                "event_id": event.event_id,
                "event_type": event.event_type,
                "order_id": event.order_id,
            },
            output_summary=result,
        )
        return result

    def quick_replan(self, rider_id: str, order_id: str, reason: str) -> tuple[dict, dict]:
        event = self.report_event(
            rider_id=rider_id,
            order_id=order_id,
            event_type="ROUTE_DEVIATED",
            message=reason,
        )
        route = self.replan(rider_id=rider_id, event_id=event["event_id"])
        quick = {
            "rider_id": rider_id,
            "order_id": order_id,
            "reason": reason,
            "event_id": event["event_id"],
            "event_type": "ROUTE_DEVIATED",
            "created_at": datetime.now(UTC).isoformat(),
        }
        flush_rider_decision_trace(
            rider_id=rider_id,
            trace_name="rider-quick-replan",
            input_data=quick,
            output_summary={"route_id": route.get("route_id"), "status": route.get("status")},
        )
        return quick, route

    def insert_order(
        self,
        rider_id: str,
        order_id: str,
        merchant_name: str,
        pickup_location_name: str,
        delivery_location_name: str,
        estimated_ready_in_minutes: int,
        promise_delivery_in_minutes: int,
    ) -> dict:
        return self.order_state_service.insert_order(
            rider_id=rider_id,
            order_id=order_id,
            merchant_name=merchant_name,
            pickup_location_name=pickup_location_name,
            delivery_location_name=delivery_location_name,
            estimated_ready_in_minutes=estimated_ready_in_minutes,
            promise_delivery_in_minutes=promise_delivery_in_minutes,
        )

    def record_suggestion_feedback(
        self,
        rider_id: str,
        route_id: str,
        action: str,
        reason: str | None = None,
    ) -> dict:
        event = {
            "feedback_id": f"fb_{uuid4().hex[:10]}",
            "rider_id": rider_id,
            "route_id": route_id,
            "action": action,
            "reason": (reason or "").strip(),
            "created_at": datetime.now(UTC).isoformat(),
        }
        self._suggestion_feedbacks.append(event)
        if len(self._suggestion_feedbacks) > 200:
            self._suggestion_feedbacks = self._suggestion_feedbacks[-200:]
        recent_same_rider = [f for f in self._suggestion_feedbacks if f["rider_id"] == rider_id][-3:]
        ignore_streak = 0
        for item in reversed(recent_same_rider):
            if item["action"] == "IGNORE":
                ignore_streak += 1
            else:
                break
        if action == "IGNORE" and ignore_streak >= 2:
            event["strategy_hint"] = "连续忽略建议，建议触发一次轻量重规划并复核当前风险订单。"
            event["suggest_replan"] = True
        else:
            event["strategy_hint"] = ""
            event["suggest_replan"] = False
        flush_rider_decision_trace(
            rider_id=rider_id,
            trace_name="rider-suggestion-feedback",
            input_data={
                "route_id": route_id,
                "action": action,
                "reason": event["reason"],
            },
            output_summary={
                "feedback_id": event["feedback_id"],
                "status": "accepted",
                "action": action,
                "suggest_replan": event["suggest_replan"],
            },
        )
        return {"status": "accepted", **event}


rider_copilot_service = RiderCopilotService()
