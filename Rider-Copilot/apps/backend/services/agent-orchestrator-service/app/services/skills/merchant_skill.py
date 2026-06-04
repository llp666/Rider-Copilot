from __future__ import annotations

import os

import httpx

from app.services.domain.models import RiderOrder


class MerchantSkill:
    def get_prepare_status(self, order: RiderOrder) -> dict:
        url = os.getenv("NOWGO_MCP_MERCHANT_URL", "http://127.0.0.1:8603")
        try:
            with httpx.Client(timeout=1.5) as client:
                resp = client.post(
                    f"{url}/mcp/merchant/prepare-status",
                    json={
                        "order_id": order.order_id,
                        "estimated_ready_in_minutes": order.estimated_ready_in_minutes,
                    },
                )
            if resp.status_code == 200:
                return dict(resp.json())
        except Exception:
            pass
        delayed = order.estimated_ready_in_minutes > 10
        return {
            "order_id": order.order_id,
            "estimated_ready_in_minutes": order.estimated_ready_in_minutes,
            "is_delayed": delayed,
        }
