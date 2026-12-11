"""流量摘要的入库白名单和代理传输计量。"""
from __future__ import annotations

import re
from typing import Any, Mapping

from core.browser.traffic_events import _int_value, _now_iso
from core.storage.browser_traffic import upsert_summary


_CACHE_COUNTER_KEYS = (
    "cache_local_request_count", "cache_native_request_count",
    "cache_local_served_bytes", "cache_avoided_upstream_bytes",
    "cache_fill_download_bytes", "cache_fill_request_count",
)
_PUBLIC_CACHE_COUNTER_KEYS = (
    "hits", "misses", "stores", "rejected", "errors", "eligible",
    "local_served_bytes", "avoided_upstream_bytes", "anonymous_fill_bytes",
    "anonymous_requests", "native_hits", "credentialed_skipped",
    "metadata_timeouts", "command_timeouts", "unconfirmed_fulfills",
    "queue_skipped", "coalesced_fills", "lookup_timeouts", "anonymous_timeouts",
    "body_requests", "body_responses", "body_failures", "body_timeouts", "body_shutdown_pending",
)
_PUBLIC_CACHE_REJECT_REASONS = (
    "url_not_versioned", "request_method", "request_credentials", "request_bypass",
    "response_status", "response_headers", "response_set_cookie", "response_mime",
    "response_charset", "response_vary", "response_cache_control", "response_age",
    "response_expired", "response_redirect", "response_service_worker", "resource_type",
    "metadata_request_extra_missing", "metadata_response_extra_missing", "request_failed",
    "body_invalid", "body_too_large", "store_unavailable",
)
_PUBLIC_CACHE_ERROR_REASONS = (
    "startup", "connection", "send", "command_network_ready", "command_fetch_ready",
    "command_body", "command_fulfill", "command_other", "body_timeout",
    "metadata_timeout", "lookup_timeout", "queue_full", "worker", "shutdown_pending_body",
)


def _correlation_payload(
    *,
    proxy_lease_id: str | None = None,
    account_id: int | None = None,
    purpose: str | None = None,
    operation_task_id: int | None = None,
    operation_run_id: int | None = None,
    registration_job_id: int | None = None,
    route_attempt_no: int | None = None,
) -> dict[str, Any]:
    def optional_int(value: int | None) -> int | None:
        if value is None or str(value).strip() == "":
            return None
        return int(value)

    return {
        "proxy_lease_id": str(proxy_lease_id or "").strip()[:160] or None,
        "account_id": optional_int(account_id),
        "purpose": str(purpose or "").strip()[:80] or None,
        "operation_task_id": optional_int(operation_task_id),
        "operation_run_id": optional_int(operation_run_id),
        "registration_job_id": optional_int(registration_job_id),
        "route_attempt_no": optional_int(route_attempt_no),
    }


def persist_summary(
    *,
    summary_key: str,
    summary: Mapping[str, Any],
    proxy_lease_id: str | None = None,
    account_id: int | None = None,
    purpose: str | None = None,
    operation_task_id: int | None = None,
    operation_run_id: int | None = None,
    registration_job_id: int | None = None,
    route_attempt_no: int | None = None,
) -> int:
    """Idempotently persist a summary allowlist; raw event fields are ignored."""
    if not str(summary_key or "").strip():
        raise ValueError("traffic summary_key 不能为空")
    upload = _int_value(summary.get("upload_bytes"))
    download = _int_value(summary.get("download_bytes"))
    payload = {
        "summary_key": str(summary_key).strip()[:240],
        "source": str(summary.get("source") or "roxy_cdp").strip()[:80] or "roxy_cdp",
        "method": str(summary.get("method") or "cdp").strip()[:80] or "cdp",
        "availability": str(summary.get("availability") or "available").strip()[:40] or "available",
        "unavailable_reason": str(summary.get("unavailable_reason") or "").strip()[:240] or None,
        "started_at": summary.get("started_at") or _now_iso(),
        "ended_at": summary.get("ended_at") or _now_iso(),
        "upload_bytes": upload,
        "download_bytes": download,
        "total_bytes": upload + download,
        "request_count": _int_value(summary.get("request_count")),
        "failed_count": _int_value(summary.get("failed_count")),
        "unfinished_count": _int_value(summary.get("unfinished_count")),
        "unknown_count": _int_value(summary.get("unknown_count")),
    }
    payload.update(_correlation_payload(
        proxy_lease_id=proxy_lease_id,
        account_id=account_id,
        purpose=purpose,
        operation_task_id=operation_task_id,
        operation_run_id=operation_run_id,
        registration_job_id=registration_job_id,
        route_attempt_no=route_attempt_no,
    ))
    payload.update({key: _int_value(summary.get(key)) for key in _CACHE_COUNTER_KEYS})
    if isinstance(summary.get("public_asset_cache"), Mapping):
        payload["public_asset_cache"] = _safe_public_asset_cache(summary["public_asset_cache"])
    if isinstance(summary.get("proxy_transport"), Mapping):
        payload["proxy_transport"] = _safe_proxy_transport(summary["proxy_transport"])
    for key in ("resource_details", "js_coverage"):
        if key in summary:
            # 诊断对象由有界采集器构造；只保留其固定元数据投影。
            from core.browser.traffic_diagnostics import sanitize_diagnostics
            payload.update(sanitize_diagnostics({key: summary[key]}))
    if payload["source"] == "protocol_http":
        # 协议统计只接受固定数值/枚举；原始诊断字段不能进入普通汇总。
        payload.update({key: _int_value(summary.get(key)) for key in (
            "duration_ms", "redirect_count", "decoded_response_bytes",
            "upload_observed_count", "download_observed_count", "byte_unknown_count",
        )})
        families = summary.get("status_families")
        payload["status_families"] = {
            family: _int_value(families.get(family)) if isinstance(families, Mapping) else 0
            for family in ("1xx", "2xx", "3xx", "4xx", "5xx", "unknown")
        }
        payload["byte_semantics"] = "http_transfer_body_without_headers_tls"
        for field in ("registration_attempt_id", "registration_run_id"):
            identifier = summary.get(field)
            payload[field] = int(identifier) if identifier is not None else None
    return upsert_summary(payload)


def _safe_public_asset_cache(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """公共缓存只保存固定策略、计数和原因分类，不接收资源或身份信息。"""
    def count(value: Any) -> int:
        try:
            return min(2**63 - 1, _int_value(value))
        except OverflowError:
            return 0

    result = {key: count(snapshot.get(key)) for key in _PUBLIC_CACHE_COUNTER_KEYS}
    mode = snapshot.get("mode")
    policy = snapshot.get("policy")
    result["mode"] = mode if isinstance(mode, str) and mode in {"off", "observe", "enabled"} else "unknown"
    result["policy"] = policy if isinstance(policy, str) and policy in {"strict", "token_refresh"} else "unknown"
    for key, reasons in (("reject_reasons", _PUBLIC_CACHE_REJECT_REASONS),
                         ("error_reasons", _PUBLIC_CACHE_ERROR_REASONS)):
        raw = snapshot.get(key)
        result[key] = {
            reason: count(raw.get(reason))
            for reason in reasons
            if isinstance(raw, Mapping) and reason in raw
        }
    return result


def _safe_proxy_transport(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    fields = ("upload_bytes", "download_bytes", "connection_count", "failed_connection_count",
              "blocked_connection_count", "connect_retry_count", "recovered_connection_count")
    result = {key: _int_value(snapshot.get(key)) for key in fields}
    result.update(available=bool(snapshot.get("available")),
                  total_bytes=result["upload_bytes"] + result["download_bytes"],
                  attribution="proxy_connection_destination",
                  byte_semantics="tunnel_payload_including_tls_without_tcp_ip",
                  note="隧道传输含 TLS、浏览器启动和后台请求；与页面字节重叠，不相加；不含代理握手、TCP/IP 开销、缓存匿名填充或代理商账单")
    destinations = []
    for item in list(snapshot.get("destinations") or [])[:10000]:
        if not isinstance(item, Mapping):
            continue
        host = str(item.get("host") or "").lower().rstrip(".")
        if not re.fullmatch(r"[a-z0-9_.:\[\]-]{1,253}", host):
            continue
        row = {key: _int_value(item.get(key)) for key in fields}
        row.update(host=host, port=min(65535, _int_value(item.get("port"))),
                   total_bytes=row["upload_bytes"] + row["download_bytes"])
        destinations.append(row)
    result["destinations"] = destinations
    for key in fields[2:]:
        result[key] = sum(row[key] for row in destinations)
    return result


def _transport_window(snapshot, baseline):
    """保留窗口再次使用时仅计新窗口，避免重复累计历史隧道字节。"""
    fields = ("upload_bytes", "download_bytes", "connection_count", "failed_connection_count",
              "blocked_connection_count", "connect_retry_count", "recovered_connection_count")
    result = dict(snapshot)
    for key in fields:
        result[key] = max(0, _int_value(snapshot.get(key)) - _int_value(baseline.get(key)))
    prior = {(row.get("host"), row.get("port")): row for row in baseline.get("destinations", [])}
    result["destinations"] = []
    for row in snapshot.get("destinations", []):
        before = prior.get((row.get("host"), row.get("port")), {})
        delta = {key: max(0, _int_value(row.get(key)) - _int_value(before.get(key))) for key in fields}
        if any(delta.values()):
            result["destinations"].append(dict(delta, host=row.get("host"), port=row.get("port")))
    return _safe_proxy_transport(result)
