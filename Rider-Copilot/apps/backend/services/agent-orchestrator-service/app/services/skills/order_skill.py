from __future__ import annotations

import os

import httpx

from app.services.domain.models import RiderOrder


class OrderSkill:
    def get_active_orders(self, orders: list[RiderOrder]) -> list[dict]:
        local_items = [
            {
                "order_id": o.order_id,
                "status": o.status,
                "promise_delivery_in_minutes": o.promise_delivery_in_minutes,
            }
            for o in orders
        ]
        url = os.getenv("NOWGO_MCP_ORDER_URL", "http://127.0.0.1:8602")
        try:
            with httpx.Client(timeout=1.5) as client:
                resp = client.post(f"{url}/mcp/order/active-orders", json={"orders": local_items})
            if resp.status_code == 200:
                return list(resp.json().get("items", local_items))
        except Exception:
            pass
        return local_items
