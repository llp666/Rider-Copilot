from __future__ import annotations

from app.services.domain.models import RiderOrder


class RiskService:
    """README 8.8: risk_score = estimated_arrival / remaining_delivery."""

    @staticmethod
    def classify(risk_score: float) -> str:
        if risk_score < 0.7:
            return "low"
        if risk_score < 1.0:
            return "medium"
        return "high"

    def evaluate_orders(self, orders: list[RiderOrder], eta_by_order: dict[str, int]) -> list[dict]:
        risks: list[dict] = []
        for o in orders:
            eta = eta_by_order.get(o.order_id, 10)
            remaining = max(1, o.promise_delivery_in_minutes)
            score = eta / remaining
            risks.append(
                {
                    "order_id": o.order_id,
                    "risk_score": round(score, 3),
                    "risk_level": self.classify(score),
                }
            )
        risks.sort(key=lambda x: x["risk_score"], reverse=True)
        return risks
