from __future__ import annotations

import os

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="map_server", version="0.1.0")


class TravelTimeRequest(BaseModel):
    rider_lat: float
    rider_lng: float
    destination_name: str


class GeocodeRequest(BaseModel):
    destination_name: str


_DEFAULT_COORDS: dict[str, tuple[float, float]] = {
    "喜茶国贸店": (116.4605, 39.9087),
    "金地中心A座": (116.4591, 39.9082),
    "麦当劳建国门店": (116.4433, 39.9072),
    "SOHO B座": (116.4572, 39.9056),
    "M Stand": (116.4685, 39.9095),
    "华贸公寓": (116.4711, 39.9134),
    "新商家门店": (116.4526, 39.9068),
    "新用户地址": (116.4664, 39.9012),
}


def _amap_key() -> str:
    return os.getenv("NOWGO_AMAP_KEY", "").strip()


def _fallback_eta(destination_name: str) -> int:
    base = 6
    offset = len(destination_name) % 5
    return base + offset


def _fallback_geocode(destination_name: str) -> tuple[float, float] | None:
    if destination_name in _DEFAULT_COORDS:
        return _DEFAULT_COORDS[destination_name]
    return None


def _amap_geocode(address: str) -> tuple[float, float] | None:
    key = _amap_key()
    if not key:
        return _fallback_geocode(address)
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(
                "https://restapi.amap.com/v3/geocode/geo",
                params={"address": address, "city": "北京", "key": key},
            )
        if resp.status_code != 200:
            return _fallback_geocode(address)
        data = resp.json()
        geocodes = data.get("geocodes") or []
        if not geocodes:
            return _fallback_geocode(address)
        loc = str(geocodes[0].get("location", ""))
        lng_s, lat_s = loc.split(",")
        return (float(lng_s), float(lat_s))
    except Exception:
        return _fallback_geocode(address)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/mcp/map/travel-time")
def travel_time(payload: TravelTimeRequest) -> dict[str, int]:
    dest = _amap_geocode(payload.destination_name)
    key = _amap_key()
    if dest and key:
        try:
            with httpx.Client(timeout=2.5) as client:
                resp = client.get(
                    "https://restapi.amap.com/v3/direction/driving",
                    params={
                        "origin": f"{payload.rider_lng},{payload.rider_lat}",
                        "destination": f"{dest[0]},{dest[1]}",
                        "extensions": "base",
                        "strategy": "0",
                        "key": key,
                    },
                )
            if resp.status_code == 200:
                data = resp.json()
                paths = ((data.get("route") or {}).get("paths")) or []
                if paths:
                    sec = int(paths[0].get("duration", 0))
                    if sec > 0:
                        return {"eta_minutes": max(1, int(round(sec / 60)))}
        except Exception:
            pass
    return {"eta_minutes": _fallback_eta(payload.destination_name)}


@app.post("/mcp/map/geocode")
def geocode(payload: GeocodeRequest) -> dict[str, float | str]:
    loc = _amap_geocode(payload.destination_name)
    if loc:
        return {"destination_name": payload.destination_name, "longitude": loc[0], "latitude": loc[1]}
    fb = _fallback_geocode(payload.destination_name) or (116.397128, 39.916527)
    return {
        "destination_name": payload.destination_name,
        "longitude": fb[0],
        "latitude": fb[1],
        "source": "fallback",
    }
