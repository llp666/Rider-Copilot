from __future__ import annotations

import os

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="weather_server", version="0.1.0")


class WeatherRiskRequest(BaseModel):
    location_name: str


def _amap_key() -> str:
    return os.getenv("NOWGO_AMAP_KEY", "").strip()


def _to_risk_factor(weather: str) -> float:
    w = weather.lower()
    if "暴雨" in weather or "大雨" in weather:
        return 1.45
    if "雨" in weather or "雪" in weather or "雷" in weather:
        return 1.3
    if "雾" in weather or "沙" in weather:
        return 1.2
    if "晴" in weather:
        return 0.95
    if "cloud" in w:
        return 1.0
    return 1.0


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/mcp/weather/risk")
def weather_risk(payload: WeatherRiskRequest) -> dict:
    key = _amap_key()
    city = payload.location_name or "北京"
    if key:
        try:
            with httpx.Client(timeout=2.0) as client:
                resp = client.get(
                    "https://restapi.amap.com/v3/weather/weatherInfo",
                    params={"city": city, "extensions": "base", "key": key},
                )
            if resp.status_code == 200:
                data = resp.json()
                lives = data.get("lives") or []
                if lives:
                    weather = str(lives[0].get("weather", "cloudy"))
                    return {
                        "location": city,
                        "condition": weather,
                        "risk_factor": _to_risk_factor(weather),
                        "source": "amap",
                    }
        except Exception:
            pass
    return {
        "location": city,
        "condition": "cloudy",
        "risk_factor": 1.0,
        "source": "fallback",
    }
