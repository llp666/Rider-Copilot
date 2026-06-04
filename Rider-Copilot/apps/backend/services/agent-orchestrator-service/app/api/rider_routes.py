from __future__ import annotations

import asyncio
from collections import defaultdict

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.schemas import (
    RiderOrderInsertRequest,
    RiderEventReportRequest,
    RiderLocationRequest,
    RiderRoutePlanRequest,
    RiderQuickReplanRequest,
    RiderRouteReplanRequest,
    RiderSuggestionFeedbackRequest,
)
from app.services.core.rider_copilot_service import rider_copilot_service

router = APIRouter(tags=["rider-copilot"])

_connections: dict[str, list[WebSocket]] = defaultdict(list)


async def _broadcast(rider_id: str, payload: dict) -> None:
    dead: list[WebSocket] = []
    for ws in _connections.get(rider_id, []):
        try:
            await ws.send_json(payload)
        except Exception:
            dead.append(ws)
    if dead:
        _connections[rider_id] = [ws for ws in _connections[rider_id] if ws not in dead]


def _build_reasoning_steps(result: dict, scenario: str) -> list[str]:
    steps = result.get("steps") or []
    first = steps[0] if steps else {}
    risk_orders = result.get("risk_orders") or []
    risk_text = "、".join(f'{r.get("order_id")}({r.get("risk_level")})' for r in risk_orders[:3]) or "无高风险订单"
    lines = [
        f"[{scenario}] 已加载上下文与工具观测，当前步骤数 {len(steps)}。",
        f"风险评估：{risk_text}。",
        f"策略判断：{result.get('replan_strategy') or 'PLAN'}，下一步 {first.get('action', '-')} @ {first.get('location_name', '-')}",
        f"决策理由：{result.get('decision_reason', '暂无')}",
    ]
    historical = ((result.get("trigger_event") or {}).get("historical_context")) or result.get("historical_context")
    if isinstance(historical, dict) and historical.get("hit_count"):
        lines.insert(
            2,
            "历史经验：命中相似事件 "
            f"{historical.get('hit_count')} 次，"
            f"常用策略 {historical.get('last_strategy', 'LOCAL_REPAIR')}，"
            f"相似度 {historical.get('similarity', 0)}。",
        )
    return lines


def _chunk_text(text: str, size: int = 10) -> list[str]:
    if not text:
        return []
    return [text[i : i + size] for i in range(0, len(text), size)]


async def _emit_reasoning_stream(rider_id: str, result: dict, scenario: str) -> None:
    trace_id = f"reasoning_{scenario.lower()}_{result.get('route_id', 'unknown')}"
    route_id = str(result.get("route_id", ""))
    steps = _build_reasoning_steps(result, scenario)
    await _broadcast(
        rider_id,
        {"type": "REASONING_STARTED", "payload": {"trace_id": trace_id, "scenario": scenario, "route_id": route_id}},
    )
    for idx, text in enumerate(steps, start=1):
        for chunk_idx, chunk in enumerate(_chunk_text(text), start=1):
            await asyncio.sleep(0.03)
            await _broadcast(
                rider_id,
                {
                    "type": "REASONING_TOKEN",
                    "payload": {
                        "trace_id": trace_id,
                        "route_id": route_id,
                        "index": idx,
                        "chunk_index": chunk_idx,
                        "chunk": chunk,
                    },
                },
            )
        await _broadcast(
            rider_id,
            {
                "type": "REASONING_STEP",
                "payload": {"trace_id": trace_id, "route_id": route_id, "index": idx, "text": text},
            },
        )
    await _broadcast(
        rider_id,
        {"type": "REASONING_COMPLETED", "payload": {"trace_id": trace_id, "route_id": route_id, "steps": len(steps)}},
    )


@router.get("/api/rider/{rider_id}/tasks")
def get_rider_tasks(rider_id: str) -> dict:
    return rider_copilot_service.get_tasks(rider_id)


@router.post("/api/rider/location")
def update_rider_location(payload: RiderLocationRequest) -> dict:
    return rider_copilot_service.update_location(payload.rider_id, payload.lat, payload.lng)


@router.post("/api/event/report")
async def report_event(payload: RiderEventReportRequest) -> dict:
    result = rider_copilot_service.report_event(
        payload.rider_id,
        payload.order_id,
        payload.event_type,
        payload.message,
    )
    await _broadcast(
        payload.rider_id,
        {
            "type": "EVENT_REPORTED",
            "payload": {
                "event_id": result["event_id"],
                "need_replan": result["need_replan"],
                "need_sop": result.get("need_sop", False),
                "event_type": payload.event_type,
                "severity": result.get("severity", "medium"),
                "recommended_strategy": result.get("recommended_strategy", ""),
                "delay_minutes": result.get("delay_minutes"),
            },
        },
    )
    return result


@router.post("/api/route/plan")
async def plan_route(payload: RiderRoutePlanRequest) -> dict:
    result = rider_copilot_service.plan_route(payload.rider_id)
    await _broadcast(payload.rider_id, {"type": "ROUTE_UPDATED", "payload": result})
    await _emit_reasoning_stream(payload.rider_id, result, scenario="PLAN")
    return result


@router.post("/api/route/replan")
async def replan_route(payload: RiderRouteReplanRequest) -> dict:
    result = rider_copilot_service.replan(payload.rider_id, payload.event_id)
    if "trigger_event" in result:
        await _broadcast(
            payload.rider_id,
            {"type": "REPLAN_TRIGGERED", "payload": result["trigger_event"]},
        )
    ws_payload = dict(result)
    if "replan_diff_summary" in result:
        ws_payload["replan_diff_summary"] = result["replan_diff_summary"]
    await _broadcast(payload.rider_id, {"type": "ROUTE_UPDATED", "payload": ws_payload})
    await _emit_reasoning_stream(payload.rider_id, result, scenario="REPLAN")
    return result


@router.post("/api/order/insert")
def insert_order(payload: RiderOrderInsertRequest) -> dict:
    return rider_copilot_service.insert_order(
        rider_id=payload.rider_id,
        order_id=payload.order_id,
        merchant_name=payload.merchant_name,
        pickup_location_name=payload.pickup_location_name,
        delivery_location_name=payload.delivery_location_name,
        estimated_ready_in_minutes=payload.estimated_ready_in_minutes,
        promise_delivery_in_minutes=payload.promise_delivery_in_minutes,
    )


@router.post("/api/suggestion/feedback")
async def suggestion_feedback(payload: RiderSuggestionFeedbackRequest) -> dict:
    result = rider_copilot_service.record_suggestion_feedback(
        rider_id=payload.rider_id,
        route_id=payload.route_id,
        action=payload.action,
        reason=payload.reason,
    )
    await _broadcast(payload.rider_id, {"type": "SUGGESTION_FEEDBACK", "payload": result})
    return result


@router.post("/api/route/quick-replan")
async def quick_replan_route(payload: RiderQuickReplanRequest) -> dict:
    quick, route = rider_copilot_service.quick_replan(
        rider_id=payload.rider_id,
        order_id=payload.order_id,
        reason=payload.reason,
    )
    await _broadcast(payload.rider_id, {"type": "QUICK_REPLAN_REQUESTED", "payload": quick})
    if "trigger_event" in route:
        await _broadcast(payload.rider_id, {"type": "REPLAN_TRIGGERED", "payload": route["trigger_event"]})
    await _broadcast(payload.rider_id, {"type": "ROUTE_UPDATED", "payload": route})
    await _emit_reasoning_stream(payload.rider_id, route, scenario="QUICK_REPLAN")
    return {"status": "replanned", "quick_replan": quick, "route": route}


@router.websocket("/ws/rider/{rider_id}")
async def rider_stream(websocket: WebSocket, rider_id: str) -> None:
    await websocket.accept()
    _connections[rider_id].append(websocket)
    try:
        await websocket.send_json({"type": "CONNECTED", "payload": {"rider_id": rider_id}})
        while True:
            # Keep the channel alive; rider app can ping.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        _connections[rider_id] = [ws for ws in _connections.get(rider_id, []) if ws is not websocket]
