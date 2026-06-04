from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="merchant_server", version="0.1.0")


class PrepareStatusRequest(BaseModel):
    order_id: str
    estimated_ready_in_minutes: int


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/mcp/merchant/prepare-status")
def prepare_status(payload: PrepareStatusRequest) -> dict:
    return {
        "order_id": payload.order_id,
        "estimated_ready_in_minutes": payload.estimated_ready_in_minutes,
        "is_delayed": payload.estimated_ready_in_minutes > 10,
    }
