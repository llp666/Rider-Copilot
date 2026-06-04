"""
OpenTelemetry setup — README § 8.12 链路追踪与评测接入.

Usage (call once at startup):
    from app.telemetry import configure_tracing
    configure_tracing(app)

Env vars:
    NOWGO_OTEL_ENABLED        1 / 0  (default: 1)
    NOWGO_OTEL_ENDPOINT       OTLP HTTP endpoint (default: http://localhost:4318)
    NOWGO_OTEL_SERVICE_NAME   (default: agent-orchestrator-service)
"""
from __future__ import annotations

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import FastAPI

_ENABLED = os.getenv("NOWGO_OTEL_ENABLED", "1") == "1"
_ENDPOINT = os.getenv("NOWGO_OTEL_ENDPOINT", "http://localhost:4318")
_SERVICE = os.getenv("NOWGO_OTEL_SERVICE_NAME", "agent-orchestrator-service")


def configure_tracing(fastapi_app: "FastAPI") -> None:  # noqa: F821
    """Wire up OTel tracing to the given FastAPI instance."""
    if not _ENABLED:
        return

    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.sdk.resources import SERVICE_NAME, Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

    resource = Resource(attributes={SERVICE_NAME: _SERVICE})
    provider = TracerProvider(resource=resource)

    # Export to OTLP collector when available; always add console fallback.
    try:
        otlp_exporter = OTLPSpanExporter(endpoint=f"{_ENDPOINT}/v1/traces")
        provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
    except Exception:  # noqa: BLE001
        pass

    # Lightweight console exporter for local dev.
    provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

    trace.set_tracer_provider(provider)

    FastAPIInstrumentor().instrument_app(fastapi_app)
    HTTPXClientInstrumentor().instrument()


def get_tracer(name: str = __name__):  # noqa: ANN201
    """Return an OTel tracer (no-op if disabled)."""
    from opentelemetry import trace

    if not _ENABLED:
        return trace.get_tracer(name)
    return trace.get_tracer(name)
