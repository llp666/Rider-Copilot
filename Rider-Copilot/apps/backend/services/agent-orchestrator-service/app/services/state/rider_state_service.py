from __future__ import annotations

from datetime import UTC, datetime
from threading import Lock

from app.services.domain.models import RiderState


class RiderStateService:
    def __init__(self) -> None:
        self._lock = Lock()
        self._state_by_rider: dict[str, RiderState] = {}

    def get_or_create(self, rider_id: str) -> RiderState:
        with self._lock:
            return self._state_by_rider.setdefault(rider_id, RiderState(rider_id=rider_id))

    def update_location(self, rider_id: str, lat: float, lng: float) -> dict:
        with self._lock:
            state = self._state_by_rider.setdefault(rider_id, RiderState(rider_id=rider_id))
            state.lat = lat
            state.lng = lng
            state.updated_at = datetime.now(UTC)
        return {"success": True, "need_replan": False}

    def set_current_route(self, rider_id: str, route_id: str) -> None:
        with self._lock:
            state = self._state_by_rider.setdefault(rider_id, RiderState(rider_id=rider_id))
            state.current_route_id = route_id
