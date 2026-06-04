from __future__ import annotations

import os

import httpx


class WeatherSkill:
    def get_weather_risk(self, location_name: str) -> dict:
        url = os.getenv("NOWGO_MCP_WEATHER_URL", "http://127.0.0.1:8604")
        try:
            with httpx.Client(timeout=1.5) as client:
                resp = client.post(f"{url}/mcp/weather/risk", json={"location_name": location_name})
            if resp.status_code == 200:
                return dict(resp.json())
        except Exception:
            pass
        return {
            "location": location_name,
            "condition": "cloudy",
            "risk_factor": 1.0,
        }
