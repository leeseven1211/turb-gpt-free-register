"""代理池注册目标预检。

``ipinfo.io`` 只能证明出口存在且国家匹配，不能证明 ``chatgpt.com`` /
Cloudflare 会放行。注册代理在入池前还要过目标级预检；sentinel_rs 的
Cloudflare 判定依赖原生 HTTP 客户端，Python requests/curl_cffi 可能返回
200 而原生端仍然 403，因此 sentinel_rs 驱动直接复用原生 ``--preflight``。
"""
from __future__ import annotations

import logging
import os
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger("core.proxy_preflight")

_DEFAULT_TIMEOUT = 30.0
_MAX_DETAIL = 240
_CACHE_TTL = 600.0
_CACHE_LIMIT = 5000
_CACHE_LOCK = threading.Lock()
_CACHE: dict[str, tuple[float, "TargetPreflightResult"]] = {}


@dataclass(frozen=True)
class TargetPreflightResult:
    ok: bool
    code: str
    detail: str = ""


def _safe_detail(text: str, proxy_url: str) -> str:
    cleaned = str(text or "").replace(proxy_url, "<proxy>")
    cleaned = " ".join(cleaned.split())
    return cleaned[:_MAX_DETAIL]


def _registration_driver() -> str:
    try:
        from config import roxybrowser as cfg
        from core.registration.driver_selection import normalize_registration_driver

        return normalize_registration_driver(str(getattr(cfg, "REGISTRATION_DRIVER", "roxy") or "roxy"))
    except Exception:
        return "roxy"


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _sentinel_preflight(proxy_url: str, timeout: float) -> TargetPreflightResult:
    try:
        from core.kernels.rust.sentinel_rs.bridge import resolve_binary

        binary = resolve_binary()
    except Exception as exc:
        # 预检自身不可用时不能把整池线路全部退役；保留 ipinfo 结果并告警。
        logger.warning("[代理池] sentinel 目标预检不可用，跳过: %s", type(exc).__name__)
        return TargetPreflightResult(True, "chatgpt_preflight_skipped", "sentinel binary unavailable")

    env = dict(os.environ)
    # 不使用 --proxy 参数，避免代理凭据出现在本机进程命令行。
    env["SENTINEL_PROXY"] = proxy_url
    try:
        proc = subprocess.run(
            [str(binary), "register", "--preflight", "--live"],
            cwd=str(_project_root()),
            env=env,
            capture_output=True,
            text=True,
            timeout=max(1.0, float(timeout)),
        )
    except subprocess.TimeoutExpired:
        return TargetPreflightResult(False, "chatgpt_preflight_timeout")
    except OSError as exc:
        logger.warning("[代理池] sentinel 目标预检执行失败，跳过: %s", type(exc).__name__)
        return TargetPreflightResult(True, "chatgpt_preflight_skipped", type(exc).__name__)

    output = f"{proc.stdout or ''}\n{proc.stderr or ''}"
    if proc.returncode == 0:
        return TargetPreflightResult(True, "chatgpt_preflight_ok", "warmup ok")
    lower = output.lower()
    if "warmup" in lower and "403" in lower:
        code = "chatgpt_preflight_warmup_403"
    elif "warmup" in lower:
        code = "chatgpt_preflight_warmup_failed"
    elif "authorize" in lower:
        code = "chatgpt_preflight_authorize_failed"
    elif "signin" in lower:
        code = "chatgpt_preflight_signin_failed"
    else:
        code = "chatgpt_preflight_failed"
    return TargetPreflightResult(False, code, _safe_detail(output, proxy_url))


def _http_preflight(proxy_url: str, timeout: float) -> TargetPreflightResult:
    """非 sentinel_rs 驱动的轻量目标检查；与协议会话一样使用 curl_cffi。"""
    try:
        from curl_cffi import requests as curl_requests
        from config.browser import resolve_impersonate

        try:
            impersonate = resolve_impersonate()
        except Exception:
            impersonate = "chrome146"
        response = curl_requests.get(
            "https://chatgpt.com/api/auth/csrf",
            proxies={"http": proxy_url, "https": proxy_url},
            impersonate=impersonate,
            timeout=max(1.0, float(timeout)),
            headers={"Accept": "*/*"},
        )
        if 200 <= response.status_code < 300 and response.cookies.get("oai-did"):
            return TargetPreflightResult(True, "chatgpt_preflight_ok", "csrf ok")
        code = "chatgpt_preflight_warmup_403" if response.status_code == 403 else "chatgpt_preflight_warmup_failed"
        return TargetPreflightResult(False, code, f"HTTP {response.status_code}")
    except Exception as exc:
        return TargetPreflightResult(False, "chatgpt_preflight_failed", _safe_detail(str(exc), proxy_url))


def registration_target_preflight(proxy_url: str, *, exit_ip: str | None = None,
                                    timeout: float = _DEFAULT_TIMEOUT) -> TargetPreflightResult:
    """按当前注册驱动检查代理能否进入 ChatGPT 注册链路。

    ``exit_ip`` 参与缓存键：711 同一网关 endpoint 可能轮换出口 IP，只按 URL
    缓存会把旧 IP 的 403 错误套到新会话上。
    """
    proxy_url = str(proxy_url or "").strip()
    if not proxy_url or not proxy_url.lower().startswith(("http://", "https://")):
        return TargetPreflightResult(True, "chatgpt_preflight_skipped", "non-http proxy")
    cache_key = f"{proxy_url}|{str(exit_ip or '').strip()}"
    now = time.monotonic()
    with _CACHE_LOCK:
        cached = _CACHE.get(cache_key)
        if cached is not None and now - cached[0] < _CACHE_TTL:
            return cached[1]
    result = (
        _sentinel_preflight(proxy_url, timeout)
        if _registration_driver() == "sentinel_rs"
        else _http_preflight(proxy_url, timeout)
    )
    with _CACHE_LOCK:
        if len(_CACHE) >= _CACHE_LIMIT:
            _CACHE.clear()
        _CACHE[cache_key] = (time.monotonic(), result)
    return result
