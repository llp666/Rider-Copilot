from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="order_server", version="0.1.0")


class ActiveOrdersRequest(BaseModel):
    orders: list[dict]


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/mcp/order/active-orders")
def active_orders(payload: ActiveOrdersRequest) -> dict[str, list[dict]]:
    return {"items": payload.orders}
