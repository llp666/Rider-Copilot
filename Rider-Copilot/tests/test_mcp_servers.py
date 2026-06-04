from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).parent.parent


def load_app(module_name: str, path: Path):
    if module_name in sys.modules:
        return sys.modules[module_name].app
    spec = importlib.util.spec_from_file_location(module_name, path)
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    mod.__name__ = module_name
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod.app


map_app = load_app("mcp_map_server", ROOT / "mcp_servers/map_server/main.py")
merchant_app = load_app("mcp_merchant_server", ROOT / "mcp_servers/merchant_server/main.py")
order_app = load_app("mcp_order_server", ROOT / "mcp_servers/order_server/main.py")
sop_app = load_app("mcp_sop_server", ROOT / "mcp_servers/sop_server/main.py")
weather_app = load_app("mcp_weather_server", ROOT / "mcp_servers/weather_server/main.py")


def test_map_server() -> None:
    client = TestClient(map_app)
    resp = client.post(
        "/mcp/map/travel-time",
        json={"rider_lat": 39.9, "rider_lng": 116.3, "destination_name": "金地中心A座"},
    )
    assert resp.status_code == 200
    assert "eta_minutes" in resp.json()


def test_order_server() -> None:
    client = TestClient(order_app)
    resp = client.post(
        "/mcp/order/active-orders",
        json={"orders": [{"order_id": "order_1", "status": "WAITING_PICKUP", "promise_delivery_in_minutes": 12}]},
    )
    assert resp.status_code == 200
    assert len(resp.json()["items"]) == 1


def test_merchant_server() -> None:
    client = TestClient(merchant_app)
    resp = client.post(
        "/mcp/merchant/prepare-status",
        json={"order_id": "order_1", "estimated_ready_in_minutes": 15},
    )
    assert resp.status_code == 200
    assert resp.json()["is_delayed"] is True


def test_weather_server() -> None:
    client = TestClient(weather_app)
    resp = client.post("/mcp/weather/risk", json={"location_name": "guomao"})
    assert resp.status_code == 200
    assert "risk_factor" in resp.json()


def test_sop_server() -> None:
    client = TestClient(sop_app)
    resp = client.post("/mcp/sop/search", json={"event_type": "USER_UNREACHABLE", "query": "用户电话无法接通"})
    assert resp.status_code == 200
    assert "content" in resp.json()
