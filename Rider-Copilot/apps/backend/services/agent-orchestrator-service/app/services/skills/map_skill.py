from __future__ import annotations

import os

import httpx

from app.services.domain.models import RiderState


class MapSkill:
    def get_travel_time_minutes(self, rider_state: RiderState, destination_name: str) -> int:
        url = os.getenv("NOWGO_MCP_MAP_URL", "http://127.0.0.1:8601")
        try:
            with httpx.Client(timeout=1.5) as client:
                resp = client.post(
                    f"{url}/mcp/map/travel-time",
                    json={
                        "rider_lat": rider_state.lat,
                        "rider_lng": rider_state.lng,
                        "destination_name": destination_name,
                    },
                )
            if resp.status_code == 200:
                return int(resp.json().get("eta_minutes", 8))
        except Exception:
            pass
        base = 6
        offset = len(destination_name) % 5
        return base + offset
