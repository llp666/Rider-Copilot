"""
README 第六步：Langfuse — 记录 Agent 规划 / 重规划摘要（可选）。

环境变量未配置时立即返回，不影响主流程。
"""
from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import httpx

_HOST = os.getenv("NOWGO_LANGFUSE_HOST", "https://cloud.langfuse.com").rstrip("/")
_PUBLIC = os.getenv("NOWGO_LANGFUSE_PUBLIC_KEY", "").strip()
_SECRET = os.getenv("NOWGO_LANGFUSE_SECRET_KEY", "").strip()


def _compact_route(result: dict[str, Any]) -> dict[str, Any]:
    steps = result.get("steps") or []
    return {
        "route_id": result.get("route_id"),
        "status": result.get("status"),
        "next_action": result.get("next_action"),
        "next_location": result.get("next_location"),
        "decision_reason": result.get("decision_reason"),
        "replan_strategy": result.get("replan_strategy"),
        "steps_count": len(steps),
        "node_trace": result.get("node_trace"),
        "risk_orders": (result.get("risk_orders") or [])[:8],
    }


def flush_rider_decision_trace(
    *,
    rider_id: str,
    trace_name: str,
    input_data: dict[str, Any],
    output_summary: dict[str, Any],
) -> None:
    if not _PUBLIC or not _SECRET:
        return

    trace_id = str(uuid4())
    ts = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    batch = [
        {
            "id": str(uuid4()),
            "type": "trace-create",
            "timestamp": ts,
            "body": {
                "id": trace_id,
                "name": trace_name,
                "userId": rider_id,
                "input": input_data,
                "output": _compact_route(output_summary),
            },
        }
    ]

    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.post(
                f"{_HOST}/api/public/ingestion",
                json={"batch": batch},
                auth=(_PUBLIC, _SECRET),
            )
        if resp.status_code >= 400:
            return
    except Exception:
        return
