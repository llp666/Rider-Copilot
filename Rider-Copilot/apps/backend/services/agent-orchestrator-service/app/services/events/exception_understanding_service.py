from __future__ import annotations

import json
import re
from pathlib import Path


class ExceptionUnderstandingService:
    """Rule-configured exception structuring for MVP."""

    def __init__(self) -> None:
        rules_path = Path(__file__).resolve().parents[7] / "data" / "exception_rules.json"
        if rules_path.is_file():
            self._mapping = json.loads(rules_path.read_text(encoding="utf-8"))
        else:
            self._mapping = {}
        self._event_aliases: dict[str, list[str]] = {
            "MERCHANT_DELAYED": ["商家", "出餐", "延迟", "还要等", "没做好", "未出餐"],
            "USER_ADDRESS_CHANGED": ["改地址", "地址变更", "地址错", "换地址"],
            "ROUTE_DEVIATED": ["偏航", "走错", "绕路", "导航偏离", "改用步行", "绕行"],
            "USER_UNREACHABLE": ["联系不上", "无法接通", "不接电话", "关机"],
            "NEW_ORDER_INSERTED": ["新增订单", "新单", "插单", "加单"],
            "VEHICLE_ISSUE": ["没电", "电车", "电量", "充电", "故障", "爆胎", "维修", "取车", "步行送达"],
        }

    @staticmethod
    def _extract_delay_minutes(message: str) -> int | None:
        matches = re.findall(r"(\d+)\s*分钟", message)
        if matches:
            return max(int(x) for x in matches)
        if "十几分钟" in message:
            return 12
        if "十分钟" in message:
            return 10
        return None

    def understand(self, event: dict | None) -> dict:
        if not event:
            return {
                "event_type": None,
                "severity": "low",
                "need_replan": False,
                "replan_strategy": "NONE",
                "evidence": ["no_event"],
                "delay_minutes": None,
            }
        original_event_type = str(event.get("event_type", "RIDER_MANUAL_REQUEST"))
        message = str(event.get("message", ""))
        event_type = original_event_type
        confidence = 1.0
        recognized_from_custom = False
        candidate_scores: list[dict] = []
        if original_event_type == "CUSTOM" or original_event_type not in self._mapping:
            scored: list[tuple[str, int]] = []
            for candidate, aliases in self._event_aliases.items():
                score = sum(1 for kw in aliases if kw in message)
                scored.append((candidate, score))
            scored.sort(key=lambda x: x[1], reverse=True)
            best_type, best_score = scored[0]
            second_score = scored[1][1] if len(scored) > 1 else 0
            candidate_scores = [
                {"event_type": et, "score": sc}
                for et, sc in scored[:3]
                if sc > 0
            ]
            if best_score > 0:
                event_type = best_type
                confidence = min(0.55 + best_score * 0.1 + max(0, best_score - second_score) * 0.08, 0.98)
                recognized_from_custom = True
            else:
                event_type = "RIDER_MANUAL_REQUEST"
                confidence = 0.35
                recognized_from_custom = True
        info = self._mapping.get(
            event_type,
            {"severity": "medium", "replan_strategy": "LOCAL_REPAIR", "need_replan": True},
        )
        delay_minutes = self._extract_delay_minutes(message)
        evidence = [f"event_type={event_type}", f"original_event_type={original_event_type}"]
        if "延迟" in message or "等" in message:
            evidence.append("message_contains_delay_hint")
        if "改地址" in message or "地址" in message:
            evidence.append("message_contains_address_hint")
        if "联系不上" in message or "无法接通" in message:
            evidence.append("message_contains_unreachable_hint")
        if delay_minutes is not None:
            evidence.append(f"delay_minutes_extracted={delay_minutes}")
        if recognized_from_custom:
            evidence.append("custom_event_auto_recognized")
            if candidate_scores:
                evidence.append(
                    "candidate_scores="
                    + ",".join(f'{x["event_type"]}:{x["score"]}' for x in candidate_scores)
                )
        return {
            "event_type": event_type,
            "original_event_type": original_event_type,
            "severity": info["severity"],
            "need_replan": bool(info.get("need_replan", True)),
            "replan_strategy": info["replan_strategy"],
            "evidence": evidence,
            "delay_minutes": delay_minutes,
            "recognized_from_custom": recognized_from_custom,
            "confidence": round(confidence, 3),
            "candidate_scores": candidate_scores,
        }
