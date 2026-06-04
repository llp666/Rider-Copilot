from pathlib import Path

from dotenv import load_dotenv

# 自服务入口向上查找仓库根目录的 .env，便于本地开发单容器外运行
for _dir in Path(__file__).resolve().parents:
    _env = _dir / ".env"
    if _env.is_file():
        load_dotenv(_env, override=False)
        break

from fastapi import FastAPI

from app.api.rider_routes import router as rider_router
from app.telemetry import configure_tracing

app = FastAPI(
    title="NowGo Agent Orchestrator Service",
    version="0.1.0",
    description="MVP service implementing plan/replan/feedback route loop.",
)
configure_tracing(app)   # § 8.12 OpenTelemetry
app.include_router(rider_router)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
