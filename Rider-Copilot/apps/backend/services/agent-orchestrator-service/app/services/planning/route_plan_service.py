from __future__ import annotations

import hashlib
import os
from uuid import uuid4

import httpx

from app.services.domain.models import RiderOrder
from app.services.planning.risk_service import RiskService

# 演示用：北京附近可落在高德视野内的稳定坐标（真实业务应由地图/MCP 返回）
_BASE_LNG = 116.397128
_BASE_LAT = 39.916527


def _mock_lng_lat(order_id: str, step_order: int, action: str) -> tuple[float, float]:
    digest = hashlib.sha256(f"{order_id}:{step_order}:{action}".encode()).digest()
    d_lng = int.from_bytes(digest[0:2], "big") / 65535.0 * 0.06 - 0.03
    d_lat = int.from_bytes(digest[2:4], "big") / 65535.0 * 0.06 - 0.03
    seq = (step_order - 1) * 0.01
    lng = round(_BASE_LNG + d_lng + seq, 6)
    lat = round(_BASE_LAT + d_lat, 6)
    return lng, lat


class RoutePlanService:
    def __init__(self, risk_service: RiskService) -> None:
        self._risk_service = risk_service

    def _validate_route(self, rider_id: str, steps: list[dict]) -> dict:
        url = os.getenv("NOWGO_MCP_ROUTE_URL", "http://127.0.0.1:8605")
        fallback = {"valid": len(steps) > 0, "step_count": len(steps), "rider_id": rider_id, "source": "local_fallback"}
        try:
            with httpx.Client(timeout=1.5) as client:
                resp = client.post(f"{url}/mcp/route/validate", json={"rider_id": rider_id, "steps": steps})
            if resp.status_code == 200:
                data = dict(resp.json())
                data["source"] = "mcp_route_server"
                return data
        except Exception:
            pass
        return fallback

    def _resolve_lng_lat(
        self,
        order_id: str,
        step_order: int,
        action: str,
        location_name: str,
    ) -> tuple[float, float]:
        url = os.getenv("NOWGO_MCP_MAP_URL", "http://127.0.0.1:8601")
        try:
            with httpx.Client(timeout=1.5) as client:
                resp = client.post(
                    f"{url}/mcp/map/geocode",
                    json={"destination_name": location_name},
                )
            if resp.status_code == 200:
                body = resp.json()
                lng = body.get("longitude")
                lat = body.get("latitude")
                if isinstance(lng, (int, float)) and isinstance(lat, (int, float)):
                    return (float(lng), float(lat))
        except Exception:
            pass
        return _mock_lng_lat(order_id, step_order, action)

    def _build_steps(
        self,
        orders: list[RiderOrder],
        travel_time_obs: dict[str, int],
        mode: str,
    ) -> tuple[list[dict], dict[str, int]]:
        if mode == "deliver_first":
            sorted_orders = sorted(
                orders,
                key=lambda o: (0 if o.status == "PICKED_UP" else 1, o.promise_delivery_in_minutes),
            )
        elif mode == "full_recompute":
            sorted_orders = sorted(
                orders,
                key=lambda o: (o.promise_delivery_in_minutes, o.estimated_ready_in_minutes),
            )
        elif mode == "insert_new_order":
            sorted_orders = sorted(
                orders,
                key=lambda o: (0 if o.order_id.startswith("order_new") else 1, o.promise_delivery_in_minutes),
            )
        else:  # local_repair
            sorted_orders = sorted(
                orders,
                key=lambda o: (0 if o.status == "PICKED_UP" else 1, o.promise_delivery_in_minutes),
            )
            if len(sorted_orders) > 2:
                sorted_orders = [sorted_orders[0], sorted_orders[2], sorted_orders[1], *sorted_orders[3:]]

        steps: list[dict] = []
        eta_cursor = 6
        eta_by_order: dict[str, int] = {}
        for idx, order in enumerate(sorted_orders, 1):
            action = "DELIVER" if order.status == "PICKED_UP" else "PICKUP"
            location = order.delivery_location_name if action == "DELIVER" else order.pickup_location_name
            eta = int(travel_time_obs.get(order.order_id, eta_cursor))
            eta_by_order[order.order_id] = eta
            lng, lat = self._resolve_lng_lat(order.order_id, idx, action, location)
            steps.append(
                {
                    "step_order": idx,
                    "action": action,
                    "order_id": order.order_id,
                    "location_name": location,
                    "eta_minutes": eta,
                    "reason": "结合地图耗时、订单时效和商家出餐状态生成执行顺序。",
                    "longitude": lng,
                    "latitude": lat,
                }
            )
            eta_cursor += 2
        return steps, eta_by_order

    def _diff_steps(self, old_steps: list[dict], new_steps: list[dict]) -> dict:
        old_ids = [s["order_id"] for s in old_steps]
        new_ids = [s["order_id"] for s in new_steps]
        old_by_id = {s["order_id"]: s for s in old_steps}
        new_by_id = {s["order_id"]: s for s in new_steps}

        inserted = [new_by_id[oid] for oid in new_ids if oid not in old_by_id]
        dropped = [old_by_id[oid] for oid in old_ids if oid not in new_by_id]

        changed: list[dict] = []
        for oid in (oid for oid in new_ids if oid in old_by_id):
            old_idx = old_ids.index(oid) + 1
            new_idx = new_ids.index(oid) + 1
            old_step = old_by_id[oid]
            new_step = new_by_id[oid]
            old_eta = int(old_step.get("eta_minutes", 0))
            new_eta = int(new_step.get("eta_minutes", 0))
            old_risk = str(old_step.get("risk_level", "low"))
            new_risk = str(new_step.get("risk_level", "low"))
            if (
                old_idx != new_idx
                or old_step["action"] != new_step["action"]
                or old_step["location_name"] != new_step["location_name"]
                or old_eta != new_eta
                or old_risk != new_risk
            ):
                changed.append(
                    {
                        "order_id": oid,
                        "from_step_order": old_idx,
                        "to_step_order": new_idx,
                        "from_action": old_step["action"],
                        "to_action": new_step["action"],
                        "from_location_name": old_step["location_name"],
                        "to_location_name": new_step["location_name"],
                        "from_eta_minutes": old_eta,
                        "to_eta_minutes": new_eta,
                        "from_risk_level": old_risk,
                        "to_risk_level": new_risk,
                    }
                )
        return {
            "inserted_steps": inserted,
            "dropped_steps": dropped,
            "changed_steps": changed,
        }

    def plan(self, rider_id: str, orders: list[RiderOrder], tool_observations: dict | None = None) -> dict:
        travel_time_obs = (tool_observations or {}).get("travel_time_minutes", {})
        steps, eta_by_order = self._build_steps(orders, travel_time_obs, mode="deliver_first")
        risks = self._risk_service.evaluate_orders(orders, eta_by_order)
        risk_by_order = {r["order_id"]: r["risk_level"] for r in risks}
        for step in steps:
            step["risk_level"] = risk_by_order.get(step["order_id"], "low")
        route_id = f"route_{uuid4().hex[:8]}"
        validation = self._validate_route(rider_id, steps)
        return {
            "route_id": route_id,
            "status": "ACTIVE",
            "next_action": steps[0]["action"],
            "next_location": steps[0]["location_name"],
            "steps": steps,
            "tool_observations": tool_observations or {},
            "route_validation": validation,
            "risk_orders": [
                {"order_id": r["order_id"], "risk_level": r["risk_level"], "reason": "基于ETA与剩余时长评估"}
                for r in risks
                if r["risk_level"] != "low"
            ],
            "decision_reason": "优先配送已取餐且时效紧迫订单，再处理待取订单。",
        }

    def replan(
        self,
        rider_id: str,
        orders: list[RiderOrder],
        event_type: str,
        event_message: str,
        event_order_id: str | None = None,
        tool_observations: dict | None = None,
    ) -> dict:
        strategy = "LOCAL_REPAIR"
        decision = "异常触发后做局部修复，控制高风险订单时效。"
        mode = "local_repair"
        if event_type == "MERCHANT_DELAYED":
            strategy = "DELIVER_FIRST_PICKUP_LATER"
            decision = "商家延迟时先送后取，避免已取订单超时。"
            mode = "deliver_first"
        elif event_type in {"USER_ADDRESS_CHANGED", "ROUTE_DEVIATED"}:
            strategy = "FULL_RECOMPUTE"
            decision = "关键位置变化后以当前位置全量重算剩余路径。"
            mode = "full_recompute"
        elif event_type == "VEHICLE_ISSUE":
            strategy = "FULL_RECOMPUTE"
            decision = "车辆异常导致运力下降，按步行/低速场景重算剩余路径并优先保时效单。"
            mode = "full_recompute"
        elif event_type == "USER_UNREACHABLE":
            strategy = "LOCAL_REPAIR"
            decision = "用户暂时联系不上，局部调整并保留主路线骨架。"
            mode = "local_repair"
        elif event_type == "NEW_ORDER_INSERTED":
            strategy = "NEW_ORDER_INSERT"
            decision = "新增订单尝试插入当前路线，优先不影响高风险单。"
            mode = "insert_new_order"

        travel_time_obs = (tool_observations or {}).get("travel_time_minutes", {})
        baseline_orders = orders
        if event_type == "NEW_ORDER_INSERTED" and event_order_id:
            baseline_orders = [o for o in orders if o.order_id != event_order_id]
        old_steps, _ = self._build_steps(baseline_orders, travel_time_obs, mode="deliver_first")
        steps, eta_by_order = self._build_steps(orders, travel_time_obs, mode=mode)
        risks = self._risk_service.evaluate_orders(orders, eta_by_order)
        risk_by_order = {r["order_id"]: r["risk_level"] for r in risks}
        for step in steps:
            step["risk_level"] = risk_by_order.get(step["order_id"], "low")
        old_risks = self._risk_service.evaluate_orders(baseline_orders, eta_by_order)
        old_risk_by_order = {r["order_id"]: r["risk_level"] for r in old_risks}
        for step in old_steps:
            step["risk_level"] = old_risk_by_order.get(step["order_id"], "low")
        validation = self._validate_route(rider_id, steps)
        diff = self._diff_steps(old_steps, steps)
        diff_summary = {
            "changed_count": len(diff["changed_steps"]),
            "inserted_count": len(diff["inserted_steps"]),
            "dropped_count": len(diff["dropped_steps"]),
        }
        return {
            "route_id": f"route_{uuid4().hex[:8]}",
            "status": "ACTIVE",
            "replan_reason": f"{event_type}: {event_message}",
            "replan_strategy": strategy,
            "next_action": steps[0]["action"],
            "next_location": steps[0]["location_name"],
            "steps": steps,
            "route_validation": validation,
            "inserted_steps": diff["inserted_steps"],
            "dropped_steps": diff["dropped_steps"],
            "changed_steps": diff["changed_steps"],
            "replan_diff_summary": diff_summary,
            "risk_orders": [
                {"order_id": r["order_id"], "risk_level": r["risk_level"], "reason": "基于ETA与剩余时长评估"}
                for r in risks
                if r["risk_level"] != "low"
            ],
            "decision_reason": decision,
        }
