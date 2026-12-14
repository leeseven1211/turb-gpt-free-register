"""浏览器流量的摘要存取、筛选与按日统计。"""
from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any

from psycopg.rows import dict_row

from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.orm import cleanbiz_traffic as traffic_queries

TRAFFIC_SUMMARIES = record_store.BROWSER_TRAFFIC
_TRAFFIC_WINDOWS = frozenset({"all", "1h", "24h", "7d"})
_BEIJING = timezone(timedelta(hours=8))


_SUMMARY_METRICS_CACHE: dict[tuple[str, str], tuple[float, tuple[int, bool], dict[str, Any]]] = {}
_SUMMARY_METRICS_CACHE_LOCK = threading.RLock()
_SUMMARY_METRICS_CACHE_TTL = 10.0


def clear_summary_metrics_cache(schema: str | None = None) -> None:
    """清空浏览器流量与代理摘要缓存。"""
    with _SUMMARY_METRICS_CACHE_LOCK:
        if schema is None:
            _SUMMARY_METRICS_CACHE.clear()
        else:
            for key in [k for k in _SUMMARY_METRICS_CACHE if k[0] == schema]:
                _SUMMARY_METRICS_CACHE.pop(key, None)


def upsert_summary(payload: dict[str, Any]) -> int:
    row_id = record_store.upsert_row_by(TRAFFIC_SUMMARIES, "summary_key", payload)
    clear_summary_metrics_cache(schema=postgres_store.schema_name())
    return row_id


def _traffic_window_cutoff(window: str | None) -> datetime | None:
    value = str(window or "all").strip().lower()
    if value not in _TRAFFIC_WINDOWS:
        raise ValueError("流量时间范围必须是 all、1h、24h 或 7d")
    hours = {"1h": 1, "24h": 24, "7d": 24 * 7}.get(value)
    return datetime.now(timezone.utc) - timedelta(hours=hours) if hours else None


def _traffic_predicates(*, window="all", **filters):
    return traffic_queries.predicates(cutoff=_traffic_window_cutoff(window), **filters)


def list_summaries(
    *,
    limit: int = 200,
    offset: int = 0,
    window: str = "all",
    state: str = "all",
    purpose: str = "",
    search: str = "",
    available_only: bool = False,
) -> list[dict[str, Any]]:
    conditions = _traffic_predicates(
        window=window,
        state=state,
        purpose=purpose,
        search=search,
        available_only=available_only,
    )
    record_store.init()
    with postgres_store.connect(row_factory=dict_row) as conn:
        return traffic_queries.page(conn, conditions, limit=max(1, min(500, int(limit or 200))),
            offset=max(0, int(offset or 0)))


def list_summaries_with_total(
    *,
    limit: int = 200,
    offset: int = 0,
    window: str = "all",
    state: str = "all",
    purpose: str = "",
    search: str = "",
    available_only: bool = False,
) -> tuple[list[dict[str, Any]], int]:
    """在同一事务快照内读取流量页面和筛选后总数。"""

    conditions = _traffic_predicates(
        window=window,
        state=state,
        purpose=purpose,
        search=search,
        available_only=available_only,
    )
    record_store.init()
    page_limit = max(1, min(500, int(limit or 200)))
    page_offset = max(0, int(offset or 0))
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        # 列表和总数必须读取同一数据库快照，避免记录变化造成页数与总数不一致。
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        items = traffic_queries.page(conn, conditions, limit=page_limit, offset=page_offset)
        total = traffic_queries.count(conn, conditions)
        return items, total


def count_summaries(
    *,
    window: str = "all",
    state: str = "all",
    purpose: str = "",
    search: str = "",
    available_only: bool = False,
) -> int:
    conditions = _traffic_predicates(
        window=window,
        state=state,
        purpose=purpose,
        search=search,
        available_only=available_only,
    )
    record_store.init()
    with postgres_store.connect(row_factory=dict_row) as conn:
        return traffic_queries.count(conn, conditions)


def summary_metrics() -> dict[str, Any]:
    """从可观测记录返回累计指标和北京时间当天指标。"""
    from core.storage.proxy import leases as proxy_lease_store

    beijing_now = datetime.now(timezone.utc).astimezone(_BEIJING)
    day_start = beijing_now.replace(hour=0, minute=0, second=0, microsecond=0)
    day_start_utc = day_start.astimezone(timezone.utc)
    day_end_utc = day_start_utc + timedelta(days=1)
    record_store.init()
    schema = postgres_store.schema_name()
    cache_key = (schema, day_start.date().isoformat())
    now_mono = time.monotonic()
    with postgres_store.connect(row_factory=dict_row) as conn:
        wm_row = traffic_queries.watermark(conn) or {}
        watermark = (int(wm_row.get("max_id") or 0), bool(wm_row.get("has_rows")))
        with _SUMMARY_METRICS_CACHE_LOCK:
            entry = _SUMMARY_METRICS_CACHE.get(cache_key)
            if entry and entry[1] == watermark and (now_mono - entry[0]) < _SUMMARY_METRICS_CACHE_TTL:
                return dict(entry[2])
        traffic = traffic_queries.metrics(conn, day_start_utc, day_end_utc)

    result = {
        "total_bytes": int(traffic["total_observed_bytes"] or 0),
        "today_bytes": int(traffic["today_observed_bytes"] or 0),
        "today_browser_count": int(traffic["today_observed_browser_records"] or 0),
        "today_request_count": int(traffic["today_observed_request_records"] or 0),
        "today_protocol_count": int(traffic["today_observed_protocol_records"] or 0),
        # proxy_leases 历史上按北京时间本地无时区时间保存。
        "today_route_count": proxy_lease_store.count_leases(
            acquired_since=day_start.replace(tzinfo=None),
            acquired_before=(day_start + timedelta(days=1)).replace(tzinfo=None),
        ),
    }
    with _SUMMARY_METRICS_CACHE_LOCK:
        _SUMMARY_METRICS_CACHE[cache_key] = (now_mono, watermark, dict(result))
    return result
