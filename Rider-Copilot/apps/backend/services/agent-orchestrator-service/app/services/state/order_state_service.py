from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.services.domain.models import RiderOrder


class OrderStateService:
    def __init__(self) -> None:
        self._orders_by_rider: dict[str, list[RiderOrder]] = {}

    def seed_orders(self) -> None:
        rider_id = "rider_001"
        self._orders_by_rider[rider_id] = [
            RiderOrder(
                order_id="order_101",
                rider_id=rider_id,
                merchant_name="喜茶国贸店",
                pickup_location_name="喜茶国贸店",
                delivery_location_name="金地中心A座",
                estimated_ready_in_minutes=1,
                promise_delivery_in_minutes=18,
                status="WAITING_PICKUP",
            ),
            RiderOrder(
                order_id="order_102",
                rider_id=rider_id,
                merchant_name="麦当劳建国门店",
                pickup_location_name="麦当劳建国门店",
                delivery_location_name="SOHO B座",
                estimated_ready_in_minutes=12,
                promise_delivery_in_minutes=35,
                status="WAITING_PICKUP",
            ),
            RiderOrder(
                order_id="order_103",
                rider_id=rider_id,
                merchant_name="咖啡店",
                pickup_location_name="M Stand",
                delivery_location_name="华贸公寓",
                estimated_ready_in_minutes=0,
                promise_delivery_in_minutes=42,
                status="PICKED_UP",
            ),
        ]

    def get_active_orders(self, rider_id: str) -> list[RiderOrder]:
        return list(self._orders_by_rider.get(rider_id, []))

    def get_tasks_payload(self, rider_id: str) -> dict:
        orders = self._orders_by_rider.get(rider_id, [])
        return {
            "rider_id": rider_id,
            "orders": [
                {
                    "order_id": o.order_id,
                    "rider_id": o.rider_id,
                    "merchant_name": o.merchant_name,
                    "pickup_location_name": o.pickup_location_name,
                    "delivery_location_name": o.delivery_location_name,
                    "estimated_ready_in_minutes": o.estimated_ready_in_minutes,
                    "promise_delivery_in_minutes": o.promise_delivery_in_minutes,
                    "status": o.status,
                    "promise_delivery_time": (
                        datetime.now(UTC) + timedelta(minutes=o.promise_delivery_in_minutes)
                    ).isoformat(),
                    "estimated_ready_time": (
                        datetime.now(UTC) + timedelta(minutes=o.estimated_ready_in_minutes)
                    ).isoformat(),
                }
                for o in orders
            ],
        }

    def insert_order(
        self,
        rider_id: str,
        order_id: str,
        merchant_name: str,
        pickup_location_name: str,
        delivery_location_name: str,
        estimated_ready_in_minutes: int,
        promise_delivery_in_minutes: int,
    ) -> dict:
        orders = self._orders_by_rider.setdefault(rider_id, [])
        if any(o.order_id == order_id for o in orders):
            return {"inserted": False, "reason": "order_exists"}
        orders.append(
            RiderOrder(
                order_id=order_id,
                rider_id=rider_id,
                merchant_name=merchant_name,
                pickup_location_name=pickup_location_name,
                delivery_location_name=delivery_location_name,
                estimated_ready_in_minutes=estimated_ready_in_minutes,
                promise_delivery_in_minutes=promise_delivery_in_minutes,
                status="WAITING_PICKUP",
            )
        )
        return {"inserted": True, "order_id": order_id}
