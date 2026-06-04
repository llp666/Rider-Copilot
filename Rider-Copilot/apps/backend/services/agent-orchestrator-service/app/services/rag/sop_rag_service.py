from __future__ import annotations

import os
from pathlib import Path

import httpx


class SopRagService:
    _DOC_NAME = {
        "MERCHANT_DELAYED": "merchant_delay.md",
        "USER_UNREACHABLE": "user_unreachable.md",
        "USER_ADDRESS_CHANGED": "address_changed.md",
        "COMMUNITY_BLOCKED": "community_blocked.md",
    }

    def __init__(self) -> None:
        self._docs_dir = Path(__file__).resolve().parents[7] / "data" / "sop_docs"

    def _load_doc(self, event_type: str) -> str | None:
        name = self._DOC_NAME.get(event_type)
        if not name:
            return None
        p = self._docs_dir / name
        if not p.is_file():
            return None
        return p.read_text(encoding="utf-8").strip()

    def search_sop(self, event_type: str, query: str = "", historical_context: dict | None = None) -> str:
        url = os.getenv("NOWGO_MCP_SOP_URL", "http://127.0.0.1:8606")
        try:
            with httpx.Client(timeout=1.5) as client:
                resp = client.post(f"{url}/mcp/sop/search", json={"event_type": event_type, "query": query})
            if resp.status_code == 200:
                content = str(resp.json().get("content", "")).strip()
                if content:
                    return content
        except Exception:
            pass
        base = self._load_doc(event_type) or "按平台异常处理SOP执行并记录处理过程。"
        if query:
            base = f"{base}（事件描述：{query}）"
        if historical_context:
            base = (
                f"{base} 历史经验：相似事件已出现 {historical_context.get('hit_count', 1)} 次，"
                f"常用策略 {historical_context.get('last_strategy', 'LOCAL_REPAIR')}。"
            )
        return base
