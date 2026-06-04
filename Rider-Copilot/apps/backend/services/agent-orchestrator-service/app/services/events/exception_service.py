from __future__ import annotations

from threading import Lock
from uuid import uuid4

from app.services.domain.models import RiderEvent


class ExceptionService:
    def __init__(self) -> None:
        self._lock = Lock()
        self._events: dict[str, RiderEvent] = {}

    def report(self, rider_id: str, order_id: str, event_type: str, message: str) -> dict:
        event_id = f"event_{uuid4().hex[:8]}"
        need_replan = event_type in {
            "MERCHANT_DELAYED",
            "USER_ADDRESS_CHANGED",
            "ROUTE_DEVIATED",
            "USER_UNREACHABLE",
            "NEW_ORDER_INSERTED",
            "VEHICLE_ISSUE",
        }
        need_sop = event_type in {"USER_UNREACHABLE", "MERCHANT_DELAYED", "USER_ADDRESS_CHANGED"}
        event = RiderEvent(
            event_id=event_id,
            rider_id=rider_id,
            order_id=order_id,
            event_type=event_type,
            message=message,
            need_replan=need_replan,
        )
        with self._lock:
            self._events[event_id] = event
        return {
            "event_id": event_id,
            "need_replan": need_replan,
            "need_sop": need_sop,
            "message": "已触发路线重规划" if need_replan else "事件已记录",
        }

    def enrich_event(
        self,
        event_id: str,
        *,
        severity: str,
        recommended_strategy: str,
        delay_minutes: int | None,
        understanding_evidence: list[str],
    ) -> None:
        with self._lock:
            event = self._events[event_id]
            event.severity = severity
            event.recommended_strategy = recommended_strategy
            event.delay_minutes = delay_minutes
            event.understanding_evidence = list(understanding_evidence)

    def get_event(self, event_id: str) -> RiderEvent:
        return self._events[event_id]

    def get_recent_events(self, rider_id: str, limit: int = 3) -> list[RiderEvent]:
        items = [e for e in self._events.values() if e.rider_id == rider_id]
        items.sort(key=lambda e: e.created_at, reverse=True)
        return items[:limit]
