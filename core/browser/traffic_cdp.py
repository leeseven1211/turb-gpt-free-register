"""与现有 CDP 采集器共享会话的流量及回执计量。"""
from __future__ import annotations

import json
import logging
import re
from collections import Counter
from typing import Any, Mapping
from urllib.parse import urlsplit

from core.browser.traffic_events import _event_kind, _int_value, _now_iso
from core.network.response_diagnostics import auth_submission_endpoint, safe_auth_error

logger = logging.getLogger("core.browser_traffic")


def _content_size(value: Any) -> int:
    """Measure one transient CDP value without retaining it in the summary."""
    if value is None:
        return 0
    if isinstance(value, (bytes, bytearray, memoryview)):
        return len(value)
    if isinstance(value, str):
        return len(value.encode("utf-8"))
    try:
        return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    except (TypeError, ValueError):
        return 0


def _safe_resource_label(url: Any) -> str:
    """Return a bounded host/path label without query strings or identifiers."""
    try:
        parsed = urlsplit(str(url or ""))
        host = str(parsed.hostname or "").strip().lower()
        path = str(parsed.path or "/")
        path = re.sub(r"/[^/]{1,120}@[^/]+", "/<redacted>", path)
        path = re.sub(r"/[A-Fa-f0-9]{24,}(?=/|$)", "/<id>", path)
        path = re.sub(r"/[A-Za-z0-9_-]{40,}(?=/|$)", "/<id>", path)
        label = f"{host}{path}" if host else path
        return label[:180]
    except Exception:
        return "<unknown>"


def _is_local_browser_resource(url: Any) -> bool:
    """Exclude Roxy/Chromium loopback resources from provider traffic bytes."""
    try:
        parsed = urlsplit(str(url or ""))
        return (parsed.scheme or "").lower() in {"devtools", "chrome-extension"} or (
            (parsed.hostname or "").lower() in {"127.0.0.1", "localhost", "::1"}
        )
    except Exception:
        return False


class _SummaryOnlyCDPSession:
    """Adapter consumed by the existing collector that keeps counters only."""

    body_capture_enabled = False
    summary_only = True

    def __init__(self, profile_id: str) -> None:
        from core.browser.traffic_diagnostics import BrowserTrafficDiagnostics
        self.diagnostics = BrowserTrafficDiagnostics()
        self.js_coverage_enabled = self.diagnostics.coverage_enabled
        self.job_id = f"traffic-{str(profile_id or 'roxy')[:32]}"
        self.current_stage = "browser"
        self.websocket_frame_count = 0
        self.started_at = _now_iso()
        self.upload_bytes = 0
        self.download_bytes = 0
        self.request_count = 0
        self.failed_count = 0
        self.unfinished_count = 0
        self.unknown_count = 0
        self.resource_type_bytes: Counter[str] = Counter()
        self.resource_type_requests: Counter[str] = Counter()
        self.cache_local_request_count = 0
        self.cache_native_request_count = 0
        self.cache_local_served_bytes = 0
        self.public_asset_cache = None
        self._pending_cache_accounting: list[dict[str, Any]] = []
        # 与现有 CDP 消费者共享同一条事件流，仅向认证回执分发白名单元数据。
        self.submission_observer = None
        self.auth_diagnostic_observer = None

    @staticmethod
    def _submission_endpoint_kind(url: Any) -> str:
        return auth_submission_endpoint(url)

    def _observe_submission(self, record: Mapping[str, Any], *, response: bool = False) -> None:
        self._observe_auth_diagnostic(record, phase="complete" if response else "request")
        callback = self.submission_observer
        if not callable(callback):
            return
        endpoint_kind = self._submission_endpoint_kind(record.get("url"))
        if not endpoint_kind:
            return
        http_method = str(record.get("method") or "").strip().upper()
        expected_method = "GET" if endpoint_kind == "nextauth_csrf" else "POST"
        # 方法缺失或页面 GET 不能证明业务提交，禁止补成 POST。
        if http_method != expected_method:
            return
        try:
            auth_error = safe_auth_error(record.get("auth_error")) if response else {}
            callback({
                "endpoint_kind": endpoint_kind,
                "http_method": http_method,
                "http_status": record.get("status") if response else None,
                "duration_ms": record.get("duration_ms"),
                "response": bool(response),
                # 仅在当前 CDP 连接内做请求/响应配对；不进入持久事实或公共投影。
                "request_id": record.get("request_id"),
                "target_id": record.get("target_id"),
                **({"started_wall_time": record.get("started_wall_time")}
                   if not response and endpoint_kind == "password_submit" else {}),
                **({"auth_error": auth_error} if auth_error else {}),
                **({"otp_resend_success": True}
                   if response and endpoint_kind == "otp_resend" and record.get("otp_resend_success") is True
                   else {}),
            })
        except Exception:
            logger.debug("[浏览器流量] 认证提交事实分发失败", exc_info=True)

    def _observe_auth_diagnostic(self, record: Mapping[str, Any], *, phase: str) -> None:
        callback = self.auth_diagnostic_observer
        if callable(callback):
            try:
                callback(record, phase=phase)
            except Exception:
                logger.debug("[浏览器流量] 认证接口诊断分发失败", exc_info=True)

    def record_network(self, record: Mapping[str, Any]) -> None:
        item = record if isinstance(record, Mapping) else {}
        self._observe_submission(item, response=True)
        self.request_count += 1
        blocked_by_data_saver = bool(item.get("_data_saver_blocked"))
        local_resource = _is_local_browser_resource(item.get("url"))
        cache_source = str(item.get("cache_source") or "network")
        locally_fulfilled = cache_source == "local"
        if locally_fulfilled:
            self.cache_local_request_count += 1
            self.cache_local_served_bytes += _int_value(item.get("encoded_data_length"))
        elif cache_source == "native":
            self.cache_native_request_count += 1
        elif cache_source == "unknown":
            self.unknown_count += 1
        upload_bytes = 0 if blocked_by_data_saver or local_resource or locally_fulfilled else (
            _int_value(item.get("request_body_bytes")) or _content_size(item.get("request_body"))
        )
        download_bytes = 0 if blocked_by_data_saver or local_resource or locally_fulfilled else _int_value(item.get("encoded_data_length"))
        self.upload_bytes += upload_bytes
        self.download_bytes += download_bytes
        resource_type = str(item.get("resource_type") or "other").strip().lower() or "other"
        self.resource_type_requests[resource_type] += 1
        self.resource_type_bytes[resource_type] += upload_bytes + download_bytes
        cache = self.public_asset_cache
        pending_accounting = (
            getattr(cache, "policy", None) == "token_refresh"
            and cache_source in {"network", "unknown", "native"}
            and _int_value(item.get("status")) == 200
            and isinstance(item.get("target_id"), str) and bool(item.get("target_id"))
            and isinstance(item.get("request_id"), str) and bool(item.get("request_id"))
            and len(self._pending_cache_accounting) < 4096
        )
        if pending_accounting:
            from core.browser.asset_cache import _asset_type

            pending_accounting = _asset_type(str(item.get("url") or ""), policy="token_refresh") is not None
        if pending_accounting:
            # 两条 CDP 连接可能先报告资源完成、后确认本地回放。这里只保留静态
            # 资源的计量身份和数值，最终按原 target/request 核验，不保存头或正文。
            self._pending_cache_accounting.append({
                "cache": cache, "target_id": item["target_id"], "request_id": item["request_id"],
                "upload_bytes": upload_bytes, "download_bytes": download_bytes,
                "encoded_bytes": _int_value(item.get("encoded_data_length")),
                "resource_type": resource_type, "source": cache_source,
                "diagnostic": {key: item[key] for key in (
                    "url", "resource_type", "status", "cache_source", "_data_saver_blocked",
                ) if key in item},
            })
        else:
            self.diagnostics.record_resource(item, upload_bytes, download_bytes)
        status = _int_value(item.get("status"))
        if not blocked_by_data_saver and (item.get("failure") or status >= 400):
            self.failed_count += 1
        if item.get("response_body_omitted") == "target_closed" and not item.get("failure"):
            self.unfinished_count += 1

    def finalize_cache_accounting(self) -> None:
        """采集停止后只扣除已确认的 AT 本地回放，未决请求保留原计量。"""
        pending, self._pending_cache_accounting = self._pending_cache_accounting, []
        for item in pending:
            try:
                source = item["cache"].request_source(item["request_id"], target_id=item["target_id"])
            except Exception:
                source = "unknown"
            if source == "local":
                self.upload_bytes -= item["upload_bytes"]
                self.download_bytes -= item["download_bytes"]
                self.resource_type_bytes[item["resource_type"]] -= item["upload_bytes"] + item["download_bytes"]
                self.cache_local_request_count += 1
                self.cache_local_served_bytes += item["encoded_bytes"]
                if item["source"] == "unknown":
                    self.unknown_count -= 1
                elif item["source"] == "native":
                    self.cache_native_request_count -= 1
            else:
                self.diagnostics.record_resource(item["diagnostic"], item["upload_bytes"], item["download_bytes"])

    def record(self, event: Mapping[str, Any]) -> None:
        item = event if isinstance(event, Mapping) else {}
        kind = _event_kind(item)
        if kind == "websocket_frame":
            size = _int_value(item.get("payload_bytes")) or _content_size(item.get("payload"))
            direction = str(item.get("direction") or "").strip().lower()
            if direction in {"out", "outgoing", "send", "sent", "upload"}:
                self.upload_bytes += size
            elif direction in {"in", "incoming", "receive", "received", "download"}:
                self.download_bytes += size
            else:
                self.unknown_count += 1
            self.resource_type_requests["websocket"] += 1
            self.resource_type_bytes["websocket"] += size
        elif kind == "capture_warning":
            self.unknown_count += 1

    def summary(self) -> dict[str, Any]:
        return {
            "source": "roxy_cdp",
            "method": "cdp",
            "availability": "available",
            "unavailable_reason": None,
            "started_at": self.started_at,
            "ended_at": _now_iso(),
            "upload_bytes": self.upload_bytes,
            "download_bytes": self.download_bytes,
            "total_bytes": self.upload_bytes + self.download_bytes,
            "request_count": self.request_count,
            "failed_count": self.failed_count,
            "unfinished_count": self.unfinished_count,
            "unknown_count": self.unknown_count,
            "resource_type_bytes": dict(sorted(self.resource_type_bytes.items())),
            "resource_type_requests": dict(sorted(self.resource_type_requests.items())),
            "cache_local_request_count": self.cache_local_request_count,
            "cache_native_request_count": self.cache_native_request_count,
            "cache_local_served_bytes": self.cache_local_served_bytes,
            **self.diagnostics.snapshot(),
        }

    def record_js_coverage(self, payload, *, supported=True):
        self.diagnostics.record_coverage(payload, supported=supported)
