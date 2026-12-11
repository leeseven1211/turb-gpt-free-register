"""Roxy 流量采集生命周期和摘要的兼容入口。"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Iterable, Mapping

from core.browser.traffic_cdp import _SummaryOnlyCDPSession
from core.browser.traffic_events import _int_value, summarize_cdp_events as summarize_cdp_events
from core.browser.traffic_payload import _safe_public_asset_cache, _transport_window, persist_summary
from core.storage.browser_traffic import (
    TRAFFIC_SUMMARIES,
    clear_summary_metrics_cache as clear_summary_metrics_cache,
    count_summaries,
    list_summaries,
    list_summaries_with_total,
    record_store as record_store,
    summary_metrics,
)

logger = logging.getLogger("core.browser_traffic")


def record_unavailable(
    *,
    summary_key: str,
    source: str,
    method: str,
    reason: str,
    proxy_lease_id: str | None = None,
    account_id: int | None = None,
    purpose: str | None = None,
    operation_task_id: int | None = None,
    operation_run_id: int | None = None,
    registration_job_id: int | None = None,
    route_attempt_no: int | None = None,
) -> int:
    return persist_summary(
        summary_key=summary_key,
        summary={
            "source": source,
            "method": method,
            "availability": "unavailable",
            "unavailable_reason": reason,
            "upload_bytes": 0,
            "download_bytes": 0,
            "request_count": 0,
            "failed_count": 0,
            "unfinished_count": 0,
            "unknown_count": 1,
        },
        proxy_lease_id=proxy_lease_id,
        account_id=account_id,
        purpose=purpose,
        operation_task_id=operation_task_id,
        operation_run_id=operation_run_id,
        registration_job_id=registration_job_id,
        route_attempt_no=route_attempt_no,
    )


def aggregate_summaries(rows: Iterable[Mapping[str, Any]] | None = None) -> dict[str, int]:
    items = list(rows if rows is not None else list_summaries())
    fields = (
        "upload_bytes",
        "download_bytes",
        "total_bytes",
        "request_count",
        "failed_count",
        "unfinished_count",
        "unknown_count",
    )
    result = {field: sum(_int_value(row.get(field)) for row in items) for field in fields}
    result["summary_count"] = len(items)
    result["unavailable_count"] = sum(
        1 for row in items if str(row.get("availability") or "") == "unavailable"
    )
    return result


def _new_roxy_collector(session: _SummaryOnlyCDPSession, debugger_address: str):
    from core.registration.debug import RoxyCDPCollector

    return RoxyCDPCollector(session, debugger_address)


class RoxyTrafficCapture:
    """Reduce one Roxy lifetime to a durable summary-only traffic row."""

    _CORRELATION_KEYS = frozenset({
        "proxy_lease_id", "account_id", "purpose", "operation_task_id",
        "operation_run_id", "registration_job_id", "route_attempt_no",
    })

    def __init__(self, opened, correlation: Mapping[str, Any] | None = None) -> None:
        self.summary_key = f"roxy:{uuid.uuid4().hex}"
        self.proxy_relay = getattr(opened, "proxy_relay", None)
        # 新端口从浏览器启动前计量；保留窗口重用时从本轮开始计量，排除任务间闲置流量。
        self.transport_baseline = (
            self.proxy_relay.traffic_snapshot()
            if self.proxy_relay is not None and hasattr(self.proxy_relay, "_traffic_capture_baseline") else {}
        )
        self.session = _SummaryOnlyCDPSession(getattr(opened, "profile_id", ""))
        self.data_saver = None
        self.public_asset_cache = None
        self.correlation: dict[str, Any] = {}
        self.update_context(**dict(correlation or {}))
        self.collector = None
        self.unavailable_reason = ""
        self.finished = False
        debugger_address = str(getattr(opened, "debugger_address", "") or "").strip()
        if not debugger_address:
            self.unavailable_reason = "roxy_debugger_address_unavailable"
            return
        try:
            self.collector = _new_roxy_collector(self.session, debugger_address)
            self.collector.start()
        except Exception as exc:
            self.collector = None
            self.unavailable_reason = f"roxy_cdp_start_failed:{type(exc).__name__}"[:240]
            logger.warning("[浏览器流量] Roxy CDP 采集启动失败：%s", type(exc).__name__)

    def set_data_saver(self, data_saver: Any) -> None:
        """Attach the optional-request blocker to the existing CDP observer."""
        self.data_saver = data_saver
        if self.collector is not None:
            self.collector.data_saver = data_saver

    def set_submission_observer(self, callback: Any) -> None:
        """把认证请求元数据分发给同一 CDP 采集连接的回执接收者。"""
        self.session.submission_observer = callback

    def set_auth_diagnostic_observer(self, callback: Any) -> None:
        """共用已有 CDP 连接记录认证接口元数据，回调负责限制字段和容量。"""
        self.session.auth_diagnostic_observer = callback

    def set_public_asset_cache(self, cache: Any) -> None:
        """本地回放与匿名填充分别计量，避免把 CDP 本地传输算成代理下载。"""
        self.public_asset_cache = cache
        self.session.public_asset_cache = cache
        if self.collector is not None:
            self.collector.public_asset_cache = cache

    def update_context(self, **correlation: Any) -> None:
        for key in self._CORRELATION_KEYS:
            value = correlation.get(key)
            replaceable = self.correlation.get(key) in (None, "")
            if key == "purpose" and self.correlation.get(key) == "roxy_browser":
                replaceable = True
            if value is not None and str(value).strip() != "" and replaceable:
                self.correlation[key] = value

    def stop(self) -> None:
        if self.finished:
            return
        self.finished = True
        if self.collector is not None:
            try:
                self.collector.stop()
            except Exception as exc:
                self.session.unknown_count += 1
                logger.warning("[浏览器流量] Roxy CDP 采集停止异常：%s", type(exc).__name__)
        try:
            self.session.finalize_cache_accounting()
            if self.unavailable_reason and self.proxy_relay is None:
                record_unavailable(
                    summary_key=self.summary_key,
                    source="roxy_cdp",
                    method="cdp",
                    reason=self.unavailable_reason,
                    **self.correlation,
                )
            else:
                summary = self.session.summary()
                if self.unavailable_reason:
                    summary.update(availability="unavailable", unavailable_reason=self.unavailable_reason)
                if self.proxy_relay is not None:
                    snapshot = self.proxy_relay.traffic_snapshot()
                    summary["proxy_transport"] = _transport_window(snapshot, self.transport_baseline)
                    self.proxy_relay._traffic_capture_baseline = snapshot
                    logger.info("[浏览器流量] 隧道传输=%s 字节，页面可观测=%s 字节；两者重叠不相加，不等于代理商账单",
                                summary["proxy_transport"]["total_bytes"], summary["total_bytes"])
                if self.public_asset_cache is not None:
                    try:
                        stats = self.public_asset_cache.snapshot()
                        if not isinstance(stats, Mapping):
                            raise TypeError("公共缓存快照必须是映射")
                    except Exception:
                        stats = {}
                        summary["unknown_count"] += 1
                    if stats.get("anonymous_accounting_complete") is False:
                        summary["unknown_count"] += 1
                        logger.warning("[浏览器流量] 公共缓存填充尚未完全收口，下载字节为已观察下界")
                    if stats.get("replay_accounting_complete") is False:
                        summary["unknown_count"] += 1
                        logger.warning("[浏览器流量] 公共缓存回放未完全确认，保留可观测字节并标记计量未知")
                    fill_bytes = _int_value(stats.get("anonymous_fill_bytes"))
                    summary["download_bytes"] += fill_bytes
                    summary["total_bytes"] += fill_bytes
                    summary["cache_fill_download_bytes"] = fill_bytes
                    summary["cache_fill_request_count"] = _int_value(stats.get("anonymous_requests"))
                    summary["cache_avoided_upstream_bytes"] = _int_value(stats.get("avoided_upstream_bytes"))
                    summary["public_asset_cache"] = _safe_public_asset_cache(stats)
                    logger.info(
                        "[浏览器流量] 公共缓存：本地命中=%s，原生命中=%s，填充下载=%s 字节，预计避免上游=%s 字节",
                        summary["cache_local_request_count"], summary["cache_native_request_count"],
                        fill_bytes, summary["cache_avoided_upstream_bytes"],
                    )
                    cache_diagnostics = summary["public_asset_cache"]
                    logger.info(
                        "[浏览器流量] 公共缓存诊断：策略=%s，写入=%s，拒绝=%s，异常=%s，拒绝原因=%s，异常原因=%s",
                        cache_diagnostics["policy"], cache_diagnostics["stores"],
                        cache_diagnostics["rejected"], cache_diagnostics["errors"],
                        cache_diagnostics["reject_reasons"], cache_diagnostics["error_reasons"],
                    )
                logger.info(
                    "[浏览器流量] Roxy资源类型汇总：bytes=%s requests=%s",
                    summary.get("resource_type_bytes") or {},
                    summary.get("resource_type_requests") or {},
                )
                self.session.diagnostics.log()
                persist_summary(
                    summary_key=self.summary_key,
                    summary=summary,
                    **self.correlation,
                )
        except Exception:
            logger.exception("[浏览器流量] 摘要持久化失败")

    def record_network(self, record: Mapping[str, Any]) -> None:
        self.session.record_network(record)

    def record(self, event: Mapping[str, Any]) -> None:
        self.session.record(event)


def start_roxy_capture(opened, **correlation: Any) -> RoxyTrafficCapture:
    # 普通流量归属独立于原始认证上下文开关；只继承同一 native 执行边界。
    from core.operations.run_log import current_context
    from core.network.protocol_traffic import current_correlation

    inherited = current_correlation()
    correlation = {**{key: value for key, value in inherited.items() if key in RoxyTrafficCapture._CORRELATION_KEYS},
                   **correlation}
    relay = getattr(opened, "proxy_relay", None)
    if relay is not None or getattr(opened, "proxy_route_retained", False) is True:
        # 原窗口仍沿用原线路；本轮刚领取的租约不能冒充实际出口。
        origin = getattr(relay, "origin_lease_id", None)
        correlation["proxy_lease_id"] = origin if isinstance(origin, str) and origin else None

    context = current_context()
    task_id, run_id = context.get("task_id"), context.get("run_id")
    if context.get("identifier_namespace") == "operation" and task_id and run_id and all(
        correlation.get(key) in (None, "") or str(correlation[key]) == str(value)
        for key, value in (("operation_task_id", task_id), ("operation_run_id", run_id))
    ):
        correlation = dict(correlation)
        for key, value in (("operation_task_id", task_id), ("operation_run_id", run_id)):
            if correlation.get(key) in (None, ""):
                correlation[key] = value
    existing = getattr(opened, "traffic_capture", None)
    if isinstance(existing, RoxyTrafficCapture):
        existing.update_context(**correlation)
        return existing
    capture = RoxyTrafficCapture(opened, correlation)
    opened.traffic_capture = capture
    return capture


def bind_roxy_capture(opened, **correlation: Any) -> None:
    capture = getattr(opened, "traffic_capture", None)
    if isinstance(capture, RoxyTrafficCapture):
        capture.update_context(**correlation)


def finish_roxy_capture(opened) -> None:
    capture = getattr(opened, "traffic_capture", None)
    if isinstance(capture, RoxyTrafficCapture):
        capture.stop()


__all__ = [
    "TRAFFIC_SUMMARIES",
    "aggregate_summaries",
    "count_summaries",
    "list_summaries",
    "list_summaries_with_total",
    "persist_summary",
    "record_unavailable",
    "RoxyTrafficCapture",
    "start_roxy_capture",
    "bind_roxy_capture",
    "finish_roxy_capture",
    "summarize_cdp_events",
    "summary_metrics",
]
