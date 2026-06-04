from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="sop_server", version="0.1.0")

DOC_NAME = {
    "MERCHANT_DELAYED": "merchant_delay.md",
    "USER_UNREACHABLE": "user_unreachable.md",
    "USER_ADDRESS_CHANGED": "address_changed.md",
    "COMMUNITY_BLOCKED": "community_blocked.md",
}


class SopSearchRequest(BaseModel):
    event_type: str
    query: str = ""


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/mcp/sop/search")
def search_sop(payload: SopSearchRequest) -> dict:
    docs_dir = Path(__file__).resolve().parents[2] / "data" / "sop_docs"
    name = DOC_NAME.get(payload.event_type)
    content = "按平台异常处理SOP执行并记录处理过程。"
    if name:
        p = docs_dir / name
        if p.is_file():
            content = p.read_text(encoding="utf-8").strip()
    if payload.query:
        content = f"{content}（事件描述：{payload.query}）"
    return {"content": content}
