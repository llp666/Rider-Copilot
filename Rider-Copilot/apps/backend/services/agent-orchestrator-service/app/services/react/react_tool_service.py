from __future__ import annotations

from app.services.domain.models import RiderOrder, RiderState
from app.services.skills.map_skill import MapSkill
from app.services.skills.merchant_skill import MerchantSkill
from app.services.skills.order_skill import OrderSkill
from app.services.skills.weather_skill import WeatherSkill


class ReactToolService:
    """Gather factual observations before decision."""

    def __init__(self) -> None:
        self._map = MapSkill()
        self._order = OrderSkill()
        self._merchant = MerchantSkill()
        self._weather = WeatherSkill()

    def collect_observations(self, rider_state: RiderState, orders: list[RiderOrder]) -> dict:
        active_orders = self._order.get_active_orders(orders)
        merchant_status = [self._merchant.get_prepare_status(o) for o in orders]
        travel_time = {
            o.order_id: self._map.get_travel_time_minutes(rider_state, o.delivery_location_name)
            for o in orders
        }
        weather = self._weather.get_weather_risk("rider_current_area")
        return {
            "active_orders": active_orders,
            "merchant_prepare_status": merchant_status,
            "travel_time_minutes": travel_time,
            "weather": weather,
        }
