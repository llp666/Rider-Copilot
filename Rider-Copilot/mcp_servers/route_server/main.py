from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="route_server", version="0.1.0")


class RoutePlanRequest(BaseModel):
    rider_id: str
    steps: list[dict]


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/mcp/route/validate")
def validate_route(payload: RoutePlanRequest) -> dict:
    return {"valid": len(payload.steps) > 0, "step_count": len(payload.steps), "rider_id": payload.rider_id}
