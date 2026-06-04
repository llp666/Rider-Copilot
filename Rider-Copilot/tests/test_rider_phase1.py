from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

SERVICE_ROOT = Path(__file__).parent.parent / "apps/backend/services/agent-orchestrator-service"


def load_app() -> FastAPI:
    mod_name = "_svc_agent_orchestrator_rider"
    if mod_name in sys.modules:
        return sys.modules[mod_name].app
    for key in list(sys.modules.keys()):
        if key == "app" or key.startswith("app."):
            del sys.modules[key]
    sys.path.insert(0, str(SERVICE_ROOT))
    spec = importlib.util.spec_from_file_location(mod_name, SERVICE_ROOT / "app/main.py")
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    mod.__name__ = mod_name
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod.app


client = TestClient(load_app())


def test_rider_tasks() -> None:
    resp = client.get("/api/rider/rider_001/tasks")
    assert resp.status_code == 200
    data = resp.json()
    assert data["rider_id"] == "rider_001"
    assert len(data["orders"]) >= 3
    sample = data["orders"][0]
    assert "pickup_location_name" in sample
    assert "delivery_location_name" in sample
    assert "estimated_ready_in_minutes" in sample
    assert "promise_delivery_in_minutes" in sample
    assert sample["risk_level"] in {"low", "medium", "high"}
    assert "recent_events" in data


def test_plan_report_replan_flow() -> None:
    plan_resp = client.post("/api/route/plan", json={"rider_id": "rider_001"})
    assert plan_resp.status_code == 200
    plan = plan_resp.json()
    assert "route_id" in plan
    assert plan["status"] == "ACTIVE"
    assert len(plan["steps"]) >= 2
    assert "tool_observations" in plan
    assert "route_validation" in plan
    assert plan["route_validation"]["valid"] is True
    assert "node_trace" in plan
    assert "LoadContextNode" in plan["node_trace"]
    assert "node_trace_details" in plan
    assert "risk_orders" in plan
    assert "decision_reason" in plan
    assert "next_location" in plan
    first_step = plan["steps"][0]
    assert isinstance(first_step.get("longitude"), float)
    assert isinstance(first_step.get("latitude"), float)

    event_resp = client.post(
        "/api/event/report",
        json={
            "rider_id": "rider_001",
            "order_id": "order_102",
            "event_type": "MERCHANT_DELAYED",
            "message": "商家还要等12分钟",
        },
    )
    assert event_resp.status_code == 200
    event = event_resp.json()
    assert event["need_replan"] is True
    assert event["need_sop"] is True
    assert event["severity"] in {"low", "medium", "high"}
    assert event["recommended_strategy"] == "DELIVER_FIRST_PICKUP_LATER"
    assert event["delay_minutes"] == 12
    assert isinstance(event["understanding_evidence"], list)
    assert "sop_context" in event

    replan_resp = client.post(
        "/api/route/replan",
        json={"rider_id": "rider_001", "event_id": event["event_id"]},
    )
    assert replan_resp.status_code == 200
    replan = replan_resp.json()
    assert replan["next_action"] == "DELIVER"
    assert len(replan["steps"]) >= 1
    assert "replan_reason" in replan
    assert replan["replan_strategy"] == "DELIVER_FIRST_PICKUP_LATER"
    assert "route_validation" in replan
    assert replan["route_validation"]["valid"] is True
    assert "node_trace" in replan
    assert "RePlanNode" in replan["node_trace"]
    assert "node_trace_details" in replan
    exception_detail = next(d for d in replan["node_trace_details"] if d["node"] == "ExceptionUnderstandingNode")
    assert exception_detail["severity"] in {"low", "medium", "high"}
    assert exception_detail["need_replan"] is True
    assert exception_detail["strategy"] == "DELIVER_FIRST_PICKUP_LATER"
    assert exception_detail["delay_minutes"] == 12
    assert "changed_steps" in replan
    assert "inserted_steps" in replan
    assert "dropped_steps" in replan
    assert "replan_diff_summary" in replan
    assert replan["replan_diff_summary"]["changed_count"] >= 0
    assert "risk_orders" in replan
    assert "trigger_event" in replan
    assert replan["trigger_event"]["event_id"] == event["event_id"]
    assert replan["trigger_event"]["event_type"] == "MERCHANT_DELAYED"
    assert replan["trigger_event"]["severity"] in {"low", "medium", "high"}
    assert replan["trigger_event"]["recommended_strategy"] == "DELIVER_FIRST_PICKUP_LATER"
    assert replan["trigger_event"]["delay_minutes"] == 12
    assert replan.get("decision_reason")
    assert isinstance(replan["steps"][0].get("longitude"), float)
    assert isinstance(replan["steps"][0].get("latitude"), float)


def test_update_location() -> None:
    resp = client.post(
        "/api/rider/location",
        json={"rider_id": "rider_001", "lat": 39.91, "lng": 116.40},
    )
    assert resp.status_code == 200
    assert resp.json()["success"] is True


def test_websocket_receives_push() -> None:
    with client.websocket_connect("/ws/rider/rider_001") as ws:
        connected = ws.receive_json()
        assert connected["type"] == "CONNECTED"

        plan_resp = client.post("/api/route/plan", json={"rider_id": "rider_001"})
        assert plan_resp.status_code == 200
        pushed = ws.receive_json()
        assert pushed["type"] == "ROUTE_UPDATED"
        assert "route_id" in pushed["payload"]


def test_websocket_replan_triggered_event() -> None:
    with client.websocket_connect("/ws/rider/rider_001") as ws:
        connected = ws.receive_json()
        assert connected["type"] == "CONNECTED"

        event_resp = client.post(
            "/api/event/report",
            json={
                "rider_id": "rider_001",
                "order_id": "order_102",
                "event_type": "MERCHANT_DELAYED",
                "message": "商家还要等12分钟",
            },
        )
        assert event_resp.status_code == 200
        event_id = event_resp.json()["event_id"]

        replan_resp = client.post(
            "/api/route/replan",
            json={"rider_id": "rider_001", "event_id": event_id},
        )
        assert replan_resp.status_code == 200

        reported = ws.receive_json()
        assert reported["type"] == "EVENT_REPORTED"

        triggered = ws.receive_json()
        assert triggered["type"] == "REPLAN_TRIGGERED"
        assert triggered["payload"]["event_id"] == event_id
        assert triggered["payload"]["event_type"] == "MERCHANT_DELAYED"
        assert triggered["payload"]["recommended_strategy"] == "DELIVER_FIRST_PICKUP_LATER"

        updated = ws.receive_json()
        assert updated["type"] == "ROUTE_UPDATED"
        assert "route_id" in updated["payload"]


def test_user_unreachable_sop_and_replan_strategy() -> None:
    event_resp = client.post(
        "/api/event/report",
        json={
            "rider_id": "rider_001",
            "order_id": "order_101",
            "event_type": "USER_UNREACHABLE",
            "message": "用户电话无法接通",
        },
    )
    assert event_resp.status_code == 200
    event = event_resp.json()
    assert event["need_replan"] is True
    assert event["need_sop"] is True
    assert "等待3分钟" in event["sop_context"]

    replan_resp = client.post(
        "/api/route/replan",
        json={"rider_id": "rider_001", "event_id": event["event_id"]},
    )
    assert replan_resp.status_code == 200
    assert replan_resp.json()["replan_strategy"] == "LOCAL_REPAIR"


def test_new_order_insert_and_replan_strategy() -> None:
    ins_resp = client.post(
        "/api/order/insert",
        json={
            "rider_id": "rider_001",
            "order_id": "order_new_001",
            "merchant_name": "新商家",
            "pickup_location_name": "新商家门店",
            "delivery_location_name": "新用户地址",
            "estimated_ready_in_minutes": 5,
            "promise_delivery_in_minutes": 28,
        },
    )
    assert ins_resp.status_code == 200
    assert ins_resp.json()["inserted"] is True

    event_resp = client.post(
        "/api/event/report",
        json={
            "rider_id": "rider_001",
            "order_id": "order_new_001",
            "event_type": "NEW_ORDER_INSERTED",
            "message": "新增顺路订单",
        },
    )
    assert event_resp.status_code == 200
    assert event_resp.json()["need_replan"] is True

    replan_resp = client.post(
        "/api/route/replan",
        json={"rider_id": "rider_001", "event_id": event_resp.json()["event_id"]},
    )
    assert replan_resp.status_code == 200
    body = replan_resp.json()
    assert body["replan_strategy"] == "NEW_ORDER_INSERT"
    assert any(step["order_id"] == "order_new_001" for step in body["steps"])
    assert any(step["order_id"] == "order_new_001" for step in body["inserted_steps"])
    assert body["replan_diff_summary"]["inserted_count"] >= 1
    if body["changed_steps"]:
        sample = body["changed_steps"][0]
        assert "from_eta_minutes" in sample
        assert "to_eta_minutes" in sample
        assert "from_risk_level" in sample
        assert "to_risk_level" in sample


def test_tasks_include_recent_exception_summary() -> None:
    event_resp = client.post(
        "/api/event/report",
        json={
            "rider_id": "rider_001",
            "order_id": "order_101",
            "event_type": "MERCHANT_DELAYED",
            "message": "商家还要等15分钟",
        },
    )
    assert event_resp.status_code == 200
    event_body = event_resp.json()

    tasks_resp = client.get("/api/rider/rider_001/tasks")
    assert tasks_resp.status_code == 200
    tasks = tasks_resp.json()
    assert "recent_events" in tasks
    assert len(tasks["recent_events"]) >= 1
    latest = tasks["recent_events"][0]
    assert latest["event_id"] == event_body["event_id"]
    assert latest["severity"] in {"low", "medium", "high"}
    assert latest["recommended_strategy"] == "DELIVER_FIRST_PICKUP_LATER"
    assert latest["delay_minutes"] == 15


def test_repeated_event_uses_exception_knowledge_base() -> None:
    payload = {
        "rider_id": "rider_001",
        "order_id": "order_102",
        "event_type": "MERCHANT_DELAYED",
        "message": "商家还要等12分钟",
    }
    first = client.post("/api/event/report", json=payload)
    assert first.status_code == 200

    second = client.post("/api/event/report", json=payload)
    assert second.status_code == 200
    body = second.json()
    assert "historical_context" in body
    assert body["historical_context"]["hit_count"] >= 2
    assert body["historical_context"]["last_strategy"] == "DELIVER_FIRST_PICKUP_LATER"
    assert body.get("sop_context", "")

    replan_resp = client.post(
        "/api/route/replan",
        json={"rider_id": "rider_001", "event_id": body["event_id"]},
    )
    assert replan_resp.status_code == 200
    replan = replan_resp.json()
    assert "trigger_event" in replan
    assert "historical_context" in replan["trigger_event"]
    assert replan["trigger_event"]["historical_context"]["hit_count"] >= 2


def test_custom_event_auto_recognition_and_replan() -> None:
    resp = client.post(
        "/api/event/report",
        json={
            "rider_id": "rider_001",
            "order_id": "order_102",
            "event_type": "CUSTOM",
            "message": "商家说还要等8分钟，先别来取",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["original_event_type"] == "CUSTOM"
    assert body["resolved_event_type"] == "MERCHANT_DELAYED"
    assert body["recognized_from_custom"] is True
    assert body["recognition_confidence"] >= 0.5
    assert body["need_replan"] is True
    assert body["recommended_strategy"] == "DELIVER_FIRST_PICKUP_LATER"
    assert isinstance(body.get("candidate_scores", []), list)


def test_custom_event_confidence_should_increase_after_history_hit() -> None:
    payload = {
        "rider_id": "rider_001",
        "order_id": "order_102",
        "event_type": "CUSTOM",
        "message": "商家说还要等8分钟，先别来取",
    }
    first = client.post("/api/event/report", json=payload)
    assert first.status_code == 200
    first_conf = float(first.json().get("recognition_confidence") or 0.0)

    second = client.post("/api/event/report", json=payload)
    assert second.status_code == 200
    body = second.json()
    second_conf = float(body.get("recognition_confidence") or 0.0)
    assert second_conf >= first_conf
    assert body.get("historical_context", {}).get("hit_count", 1) >= 2
    assert any("historical_confidence_boost=" in x for x in body.get("understanding_evidence", []))


def test_custom_vehicle_issue_should_trigger_full_recompute() -> None:
    resp = client.post(
        "/api/event/report",
        json={
            "rider_id": "rider_001",
            "order_id": "order_101",
            "event_type": "CUSTOM",
            "message": "电车半路没电，改用步行，送达延长15分钟，要在附近充电30分钟，送完这餐往返取车，总时间比原本延长45分钟。",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["resolved_event_type"] == "VEHICLE_ISSUE"
    assert body["severity"] == "high"
    assert body["recommended_strategy"] == "FULL_RECOMPUTE"
    assert body["need_replan"] is True
    assert body["delay_minutes"] == 45
    assert body["recognized_from_custom"] is True
    assert body["recognition_confidence"] >= 0.7

    replan_resp = client.post(
        "/api/route/replan",
        json={"rider_id": "rider_001", "event_id": body["event_id"]},
    )
    assert replan_resp.status_code == 200
    replan = replan_resp.json()
    assert replan["replan_strategy"] == "FULL_RECOMPUTE"


def test_suggestion_feedback_endpoint_and_ws_push() -> None:
    plan_resp = client.post("/api/route/plan", json={"rider_id": "rider_001"})
    assert plan_resp.status_code == 200
    route_id = plan_resp.json()["route_id"]

    with client.websocket_connect("/ws/rider/rider_001") as ws:
        connected = ws.receive_json()
        assert connected["type"] == "CONNECTED"

        fb_resp = client.post(
            "/api/suggestion/feedback",
            json={
                "rider_id": "rider_001",
                "route_id": route_id,
                "action": "ACKNOWLEDGE",
                "reason": "执行当前建议",
            },
        )
        assert fb_resp.status_code == 200
        body = fb_resp.json()
        assert body["status"] == "accepted"
        assert body["action"] == "ACKNOWLEDGE"
        assert body["route_id"] == route_id
        assert body["rider_id"] == "rider_001"
        assert "feedback_id" in body

        pushed = ws.receive_json()
        assert pushed["type"] == "SUGGESTION_FEEDBACK"
        assert pushed["payload"]["feedback_id"] == body["feedback_id"]
        assert pushed["payload"]["action"] == "ACKNOWLEDGE"


def test_suggestion_ignore_streak_generates_strategy_hint() -> None:
    plan_resp = client.post("/api/route/plan", json={"rider_id": "rider_001"})
    assert plan_resp.status_code == 200
    route_id = plan_resp.json()["route_id"]

    first = client.post(
        "/api/suggestion/feedback",
        json={
            "rider_id": "rider_001",
            "route_id": route_id,
            "action": "IGNORE",
            "reason": "先按经验跑",
        },
    )
    assert first.status_code == 200
    assert first.json()["suggest_replan"] is False

    second = client.post(
        "/api/suggestion/feedback",
        json={
            "rider_id": "rider_001",
            "route_id": route_id,
            "action": "IGNORE",
            "reason": "路况变化较大",
        },
    )
    assert second.status_code == 200
    body = second.json()
    assert body["suggest_replan"] is True
    assert "建议触发一次轻量重规划" in body["strategy_hint"]

    tasks_resp = client.get("/api/rider/rider_001/tasks")
    assert tasks_resp.status_code == 200
    tasks = tasks_resp.json()
    assert "recent_feedbacks" in tasks
    assert len(tasks["recent_feedbacks"]) >= 1


def test_quick_replan_endpoint_and_ws_sequence() -> None:
    with client.websocket_connect("/ws/rider/rider_001") as ws:
        connected = ws.receive_json()
        assert connected["type"] == "CONNECTED"

        resp = client.post(
            "/api/route/quick-replan",
            json={
                "rider_id": "rider_001",
                "order_id": "order_101",
                "reason": "根据建议反馈触发轻量重规划",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "replanned"
        assert body["quick_replan"]["event_type"] == "ROUTE_DEVIATED"
        assert body["quick_replan"]["order_id"] == "order_101"
        assert "route_id" in body["route"]

        quick_requested = ws.receive_json()
        assert quick_requested["type"] == "QUICK_REPLAN_REQUESTED"
        assert quick_requested["payload"]["event_type"] == "ROUTE_DEVIATED"

        triggered = ws.receive_json()
        assert triggered["type"] == "REPLAN_TRIGGERED"
        assert triggered["payload"]["event_id"] == body["quick_replan"]["event_id"]

        updated = ws.receive_json()
        assert updated["type"] == "ROUTE_UPDATED"
        assert updated["payload"]["route_id"] == body["route"]["route_id"]


def test_plan_emits_reasoning_stream() -> None:
    with client.websocket_connect("/ws/rider/rider_001") as ws:
        connected = ws.receive_json()
        assert connected["type"] == "CONNECTED"

        plan_resp = client.post("/api/route/plan", json={"rider_id": "rider_001"})
        assert plan_resp.status_code == 200

        updated = ws.receive_json()
        assert updated["type"] == "ROUTE_UPDATED"

        started = ws.receive_json()
        assert started["type"] == "REASONING_STARTED"
        assert "trace_id" in started["payload"]
        assert "route_id" in started["payload"]

        token = ws.receive_json()
        assert token["type"] == "REASONING_TOKEN"
        assert token["payload"]["route_id"] == started["payload"]["route_id"]
        assert token["payload"]["chunk"]

        step = None
        for _ in range(8):
            msg = ws.receive_json()
            if msg["type"] == "REASONING_STEP":
                step = msg
                break
        assert step is not None
        assert "text" in step["payload"]
        assert step["payload"]["route_id"] == started["payload"]["route_id"]

        # consume remaining reasoning tokens/steps until completed
        completed = None
        for _ in range(40):
            msg = ws.receive_json()
            if msg["type"] == "REASONING_COMPLETED":
                completed = msg
                break
        assert completed is not None
        assert completed["payload"]["steps"] >= 1
        assert completed["payload"]["route_id"] == started["payload"]["route_id"]
