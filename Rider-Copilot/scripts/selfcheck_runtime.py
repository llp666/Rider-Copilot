from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


def _get_json(url: str, timeout: float = 8.0) -> dict[str, Any]:
    req = Request(url, method="GET")
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw or "{}")
    except HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        if raw:
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                pass
        raise


def _get_status(url: str, timeout: float = 5.0) -> CheckResult:
    try:
        req = Request(url, method="GET")
        with urlopen(req, timeout=timeout) as resp:
            return CheckResult(url, 200 <= resp.status < 300, f"status_{resp.status}")
    except HTTPError as exc:
        return CheckResult(url, False, f"http_{exc.code}")
    except URLError as exc:
        return CheckResult(url, False, f"urlerror_{exc.reason}")
    except Exception as exc:  # noqa: BLE001
        return CheckResult(url, False, type(exc).__name__)


def _line(name: str, ok: bool, detail: str) -> str:
    mark = "PASS" if ok else "FAIL"
    return f"[{mark}] {name}: {detail}"


def main() -> int:
    gateway = "http://127.0.0.1:8080"
    orchestrator = "http://127.0.0.1:8100"
    runtime_urls = [f"{gateway}/api/route/runtime", f"{orchestrator}/api/route/runtime"]

    print("NowGo runtime self-check")
    print("-" * 32)

    # 1) basic health
    basic_checks = [
        ("gateway", f"{gateway}/healthz"),
        ("orchestrator", f"{orchestrator}/healthz"),
    ]
    basic_ok = True
    for name, url in basic_checks:
        res = _get_status(url)
        basic_ok = basic_ok and res.ok
        print(_line(name, res.ok, res.detail))

    # 2) runtime deep check
    runtime_ok = True
    runtime: dict[str, Any] | None = None
    runtime_from = ""
    for runtime_url in runtime_urls:
        try:
            cand = _get_json(runtime_url, timeout=20.0)
            if not isinstance(cand, dict) or "llm" not in cand:
                continue
            runtime = cand
            runtime_from = runtime_url
            break
        except Exception:
            continue
    if runtime is None:
        print(_line("runtime", False, "unreachable from 8080/8100"))
        return 2
    print(_line("runtime", True, f"source={runtime_from}"))

    llm = runtime.get("llm", {}) if isinstance(runtime, dict) else {}
    llm_provider = str(llm.get("active_provider", "unknown"))
    llm_fallback = str(llm.get("fallback_reason", "") or "")
    llm_ok = bool(llm_provider and llm_provider not in {"unknown", "MockLLMProvider"})
    if llm_fallback:
        llm_ok = False
    runtime_ok = runtime_ok and llm_ok
    print(_line("llm", llm_ok, f"provider={llm_provider}, fallback={llm_fallback or 'none'}"))

    # 3) service dependencies (conversation/memory/profile/tool/observability)
    deps = runtime.get("dependencies", {})
    if isinstance(deps, dict):
        for dep_name, dep in deps.items():
            ok = bool(isinstance(dep, dict) and dep.get("ok"))
            detail = str(dep.get("detail", "unknown")) if isinstance(dep, dict) else "invalid_shape"
            runtime_ok = runtime_ok and ok
            print(_line(f"dep.{dep_name}", ok, detail))

    # 4) MCP connectivity (requires updated /runtime endpoint)
    mcp = runtime.get("mcp_connectivity", {})
    if isinstance(mcp, dict) and mcp:
        mcp_all_ok = True
        for mcp_name, item in mcp.items():
            ok = bool(isinstance(item, dict) and item.get("ok"))
            detail = str(item.get("detail", "unknown")) if isinstance(item, dict) else "invalid_shape"
            mcp_all_ok = mcp_all_ok and ok
            print(_line(f"mcp.{mcp_name}", ok, detail))
        runtime_ok = runtime_ok and mcp_all_ok
    else:
        print(_line("mcp", False, "missing_in_runtime (restart 8100/8080 with latest code)"))
        runtime_ok = False

    print("-" * 32)
    all_ok = basic_ok and runtime_ok
    print("RESULT:", "READY" if all_ok else "NOT_READY")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
