from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal

OrderStatus = Literal["ASSIGNED", "WAITING_PICKUP", "PICKED_UP", "DELIVERING", "COMPLETED", "CANCELLED"]


@dataclass
class RiderOrder:
    order_id: str
    rider_id: str
    merchant_name: str
    pickup_location_name: str
    delivery_location_name: str
    estimated_ready_in_minutes: int
    promise_delivery_in_minutes: int
    status: OrderStatus


@dataclass
class RiderState:
    rider_id: str
    lat: float = 39.908
    lng: float = 116.397
    current_route_id: str | None = None
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class RiderEvent:
    event_id: str
    rider_id: str
    order_id: str
    event_type: str
    message: str
    need_replan: bool
    severity: str = "medium"
    recommended_strategy: str = "LOCAL_REPAIR"
    delay_minutes: int | None = None
    understanding_evidence: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
