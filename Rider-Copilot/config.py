"""NowGo AI — 根配置管理模块

使用 Pydantic Settings 从环境变量与项目根目录 ``.env`` 加载类型安全的配置。
微服务在 Docker 中通常只注入环境变量；本地开发时在仓库根目录放置 ``.env`` 即可。

用法::

    from config import config

    print(config.orchestrator_url)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parent


def load_project_dotenv() -> Path | None:
    """若存在仓库根目录 ``.env``，则加载（不覆盖已设置的环境变量）。"""
    candidate = _REPO_ROOT / ".env"
    if candidate.is_file():
        load_dotenv(candidate, override=False)
        return candidate
    return None


# 在读取 Settings 前先尝试加载根 .env
load_project_dotenv()


class Settings(BaseSettings):
    """应用与基础设施统一配置（环境变量为主，``.env`` 为辅）。"""

    model_config = SettingsConfigDict(
        env_file=str(_REPO_ROOT / ".env") if (_REPO_ROOT / ".env").exists() else None,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── 应用（可选，便于与通用脚手架风格对齐）────────────────────────────
    app_name: str = Field(default="NowGo AI", validation_alias=AliasChoices("NOWGO_APP_NAME", "APP_NAME"))
    app_version: str = Field(default="0.1.0", validation_alias=AliasChoices("NOWGO_APP_VERSION", "APP_VERSION"))
    debug: bool = Field(default=False, validation_alias=AliasChoices("NOWGO_DEBUG", "DEBUG"))
    host: str = Field(default="0.0.0.0", validation_alias=AliasChoices("NOWGO_HOST", "HOST"))
    port: int = Field(default=8000, validation_alias=AliasChoices("NOWGO_PORT", "PORT"))

    # ── LLM：仅 mock（离线）与通义千问（DashScope OpenAI 兼容端）──────────────
    llm_backend: str = Field(
        default="mock",
        validation_alias=AliasChoices("NOWGO_LLM_BACKEND", "LLM_BACKEND"),
    )
    qwen_api_key: str = Field(
        default="",
        validation_alias=AliasChoices(
            "DASHSCOPE_API_KEY",
            "NOWGO_QWEN_API_KEY",
        ),
    )
    qwen_model: str = Field(
        default="qwen-max",
        validation_alias=AliasChoices("DASHSCOPE_MODEL", "NOWGO_QWEN_MODEL"),
    )
    qwen_api_base: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        validation_alias=AliasChoices("DASHSCOPE_API_BASE", "NOWGO_QWEN_BASE_URL"),
    )

    # ── 存储 ───────────────────────────────────────────────────────────────
    redis_url: str = Field(default="redis://localhost:6379/0", validation_alias="NOWGO_REDIS_URL")
    postgres_dsn: str = Field(
        default="postgresql://nowgo:nowgo@localhost:5432/nowgo",
        validation_alias=AliasChoices("NOWGO_POSTGRES_DSN", "NOWGO_PG_DSN", "DATABASE_URL"),
    )
    storage_backend: str = Field(default="memory", validation_alias="NOWGO_STORAGE_BACKEND")
    pipeline_mode: str = Field(default="local", validation_alias="NOWGO_PIPELINE_MODE")

    # ── Gateway / 安全 ─────────────────────────────────────────────────────
    orchestrator_url: str = Field(
        default="http://localhost:8100",
        validation_alias="NOWGO_ORCHESTRATOR_URL",
    )
    observability_url: str = Field(
        default="http://localhost:8500",
        validation_alias="NOWGO_OBSERVABILITY_URL",
    )
    auth_enabled: bool = Field(default=False, validation_alias="NOWGO_AUTH_ENABLED")
    api_key: str = Field(default="dev-key", validation_alias=AliasChoices("NOWGO_API_KEY", "API_KEY"))
    rate_limit_rps: float = Field(default=10.0, validation_alias="NOWGO_RATE_LIMIT_RPS")
    rate_limit_burst: float = Field(default=20.0, validation_alias="NOWGO_RATE_LIMIT_BURST")

    # ── OpenTelemetry ──────────────────────────────────────────────────────
    otel_enabled: bool = Field(default=True, validation_alias="NOWGO_OTEL_ENABLED")
    otel_endpoint: str = Field(default="http://localhost:4318", validation_alias="NOWGO_OTEL_ENDPOINT")
    otel_service_name: str = Field(default="nowgo-dev", validation_alias="NOWGO_OTEL_SERVICE_NAME")

    # ── 微服务 URL（remote pipeline / 网关代理）────────────────────────────
    intent_service_url: str = Field(default="http://localhost:8201", validation_alias="NOWGO_INTENT_SERVICE_URL")
    recall_service_url: str = Field(default="http://localhost:8202", validation_alias="NOWGO_RECALL_SERVICE_URL")
    ranking_service_url: str = Field(default="http://localhost:8203", validation_alias="NOWGO_RANKING_SERVICE_URL")
    constraint_service_url: str = Field(
        default="http://localhost:8204",
        validation_alias="NOWGO_CONSTRAINT_SERVICE_URL",
    )
    replan_service_url: str = Field(default="http://localhost:8205", validation_alias="NOWGO_REPLAN_SERVICE_URL")
    planner_service_url: str = Field(default="http://localhost:8206", validation_alias="NOWGO_PLANNER_SERVICE_URL")
    conversation_service_url: str = Field(
        default="http://localhost:8301",
        validation_alias="NOWGO_CONVERSATION_SERVICE_URL",
    )
    tool_service_url: str = Field(default="http://localhost:8302", validation_alias="NOWGO_TOOL_SERVICE_URL")
    memory_service_url: str = Field(
        default="http://localhost:8303",
        validation_alias="NOWGO_MEMORY_SERVICE_URL",
    )
    profile_service_url: str = Field(default="http://localhost:8401", validation_alias="NOWGO_PROFILE_SERVICE_URL")

    # ── 观测服务缓冲 ───────────────────────────────────────────────────────
    observability_buffer_size: int = Field(default=1000, validation_alias="NOWGO_OBSERVABILITY_BUFFER_SIZE")

    # ── 前端（Vite）────────────────────────────────────────────────────────
    vite_api_base_url: str = Field(
        default="http://localhost:8080",
        validation_alias="VITE_API_BASE_URL",
    )

    # ── 高德地图 MCP（ModelScope 托管，供 Cursor / 自建 MCP 客户端使用）────────
    amap_mcp_transport: str = Field(
        default="streamable_http",
        validation_alias="NOWGO_AMAP_MCP_TRANSPORT",
    )
    amap_mcp_url: str = Field(
        default="https://mcp.api-inference.modelscope.net/5f9071c0762d49/mcp",
        validation_alias="NOWGO_AMAP_MCP_URL",
    )
    amap_mcp_enrich: bool = Field(
        default=False,
        validation_alias="NOWGO_AMAP_MCP_ENRICH",
    )

    # ──「今天吃什么」MCP（餐饮建议，贴合正餐节点）──────────────────────────────
    howtocook_mcp_transport: str = Field(
        default="streamable_http",
        validation_alias="NOWGO_HOWTOCOOK_MCP_TRANSPORT",
    )
    howtocook_mcp_url: str = Field(
        default="https://mcp.api-inference.modelscope.net/2a4db44a0d7841/mcp",
        validation_alias="NOWGO_HOWTOCOOK_MCP_URL",
    )
    howtocook_mcp_enrich: bool = Field(
        default=False,
        validation_alias="NOWGO_HOWTOCOOK_MCP_ENRICH",
    )

    # ── 高德 Web API（REST）：全城 POI 检索 + 步行路径（需开放平台 Key）──────────
    amap_web_key: str = Field(
        default="",
        validation_alias=AliasChoices("NOWGO_AMAP_WEB_KEY", "AMAP_KEY", "GAODE_KEY"),
    )
    poi_recall_source: str = Field(
        default="auto",
        validation_alias="NOWGO_POI_RECALL_SOURCE",
    )

    @field_validator("poi_recall_source", mode="before")
    @classmethod
    def _normalize_poi_recall_source(cls, v: Any) -> str:
        s = (str(v).strip().lower() if v is not None else "auto")
        return s if s in ("auto", "amap", "static") else "auto"

    @field_validator("howtocook_mcp_enrich", mode="before")
    @classmethod
    def _coerce_howtocook_mcp_enrich(cls, v: Any) -> bool:
        if isinstance(v, bool):
            return v
        if v is None or v == "":
            return False
        return str(v).strip().lower() in ("1", "true", "yes", "on", "y")

    @field_validator("amap_mcp_enrich", mode="before")
    @classmethod
    def _coerce_amap_mcp_enrich(cls, v: Any) -> bool:
        if isinstance(v, bool):
            return v
        if v is None or v == "":
            return False
        return str(v).strip().lower() in ("1", "true", "yes", "on", "y")

    @field_validator("debug", "auth_enabled", mode="before")
    @classmethod
    def _coerce_bool_flags(cls, v: Any) -> bool:
        if isinstance(v, bool):
            return v
        if v is None or v == "":
            return False
        s = str(v).strip().lower()
        return s in ("1", "true", "yes", "on", "y")

    @field_validator("otel_enabled", mode="before")
    @classmethod
    def _coerce_otel_enabled(cls, v: Any) -> bool:
        """未设置环境变量时保持默认开启 OTel。"""
        if v is None or v == "":
            return True
        if isinstance(v, bool):
            return v
        s = str(v).strip().lower()
        if s in ("0", "false", "no", "off", "n"):
            return False
        return True

    @field_validator("llm_backend", mode="before")
    @classmethod
    def _llm_backend_mock_or_qwen(cls, v: Any) -> str:
        s = (str(v).strip().lower() if v is not None else "mock")
        return s if s in ("mock", "qwen") else "mock"

    @property
    def cursor_mcp_servers(self) -> dict[str, Any]:
        """Cursor / IDE：高德 +「今天吃什么」两个 streamable_http MCP。"""
        return {
            "mcpServers": {
                "amap-maps": {
                    "type": self.amap_mcp_transport,
                    "url": self.amap_mcp_url,
                },
                "howtocook-mcp": {
                    "type": self.howtocook_mcp_transport,
                    "url": self.howtocook_mcp_url,
                },
            }
        }

    @property
    def cursor_mcp_amap(self) -> dict[str, Any]:
        """兼容旧名：等价于 ``cursor_mcp_servers``（含双 MCP）。"""
        return self.cursor_mcp_servers

    @property
    def otel_enabled_str(self) -> str:
        return "1" if self.otel_enabled else "0"


# 全局单例（进程内缓存）
config = Settings()
