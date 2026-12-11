"""浏览器流量的摘要存取、筛选与按日统计。"""
from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any

from psycopg.rows import dict_row

from core.storage import postgres as postgres_store
from core.storage import records as record_store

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


def _traffic_filter_where(
    *,
    window: str = "all",
    state: str = "all",
    purpose: str = "",
    search: str = "",
    available_only: bool = False,
) -> tuple[str, list[Any]]:
    where = ["1 = 1"]
    params: list[Any] = []
    if available_only:
        where.append('"availability" = %s')
        params.append("available")
    state_value = str(state or "all").strip().lower()[:40]
    if state_value not in {"", "all"}:
        state_value = "available" if state_value == "observed" else state_value
        where.append('"availability" = %s')
        params.append(state_value)
    purpose_value = str(purpose or "").strip()[:80]
    if purpose_value and purpose_value.lower() != "all":
        where.append('"purpose" = %s')
        params.append(purpose_value)
    search_value = str(search or "").strip()[:160]
    if search_value:
        pattern = f"%{search_value}%"
        where.append(
            "(" + " OR ".join(
                f'CAST("{column}" AS TEXT) ILIKE %s'
                for column in (
                    "summary_key", "source", "method", "proxy_lease_id", "account_id",
                    "purpose", "operation_task_id", "operation_run_id", "registration_job_id",
                )
            ) + ")"
        )
        params.extend([pattern] * 9)
    cutoff = _traffic_window_cutoff(window)
    if cutoff is not None:
        where.append(
            "(NULLIF(\"started_at\", '')::timestamptz >= %s "
            "OR NULLIF(\"ended_at\", '')::timestamptz >= %s)"
        )
        params.extend([cutoff, cutoff])
    return " AND ".join(where), params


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
    where, params = _traffic_filter_where(
        window=window,
        state=state,
        purpose=purpose,
        search=search,
        available_only=available_only,
    )
    return record_store.list_rows(
        TRAFFIC_SUMMARIES,
        where=where,
        params=params,
        order_by="id DESC",
        limit=max(1, min(500, int(limit or 200))),
        offset=max(0, int(offset or 0)),
    )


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

    where, params = _traffic_filter_where(
        window=window,
        state=state,
        purpose=purpose,
        search=search,
        available_only=available_only,
    )
    record_store.init()
    page_limit = max(1, min(500, int(limit or 200)))
    page_offset = max(0, int(offset or 0))
    table = postgres_store.qualified(TRAFFIC_SUMMARIES.name)
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        # 列表和总数必须读取同一数据库快照，避免记录变化造成页数与总数不一致。
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        cur.execute(
            f"SELECT * FROM {table} WHERE {where} ORDER BY id DESC LIMIT %s OFFSET %s",
            (*params, page_limit, page_offset),
        )
        items = [record_store.merge_row(TRAFFIC_SUMMARIES, row) for row in cur.fetchall()]
        cur.execute(f"SELECT count(*) AS n FROM {table} WHERE {where}", params)
        total = int(cur.fetchone()["n"])
        return items, total


def count_summaries(
    *,
    window: str = "all",
    state: str = "all",
    purpose: str = "",
    search: str = "",
    available_only: bool = False,
) -> int:
    where, params = _traffic_filter_where(
        window=window,
        state=state,
        purpose=purpose,
        search=search,
        available_only=available_only,
    )
    return record_store.count_rows(TRAFFIC_SUMMARIES, where=where, params=params)


def summary_metrics() -> dict[str, Any]:
    """从可观测记录返回累计指标和北京时间当天指标。"""
    from core.storage.proxy import leases as proxy_lease_store

    beijing_now = datetime.now(timezone.utc).astimezone(_BEIJING)
    day_start = beijing_now.replace(hour=0, minute=0, second=0, microsecond=0)
    day_start_utc = day_start.astimezone(timezone.utc)
    day_end_utc = day_start_utc + timedelta(days=1)
    record_store.init()
    table = postgres_store.qualified(TRAFFIC_SUMMARIES.name)
    schema = postgres_store.schema_name()
    cache_key = (schema, day_start.date().isoformat())
    now_mono = time.monotonic()
    time_expr = 'NULLIF("started_at", \'\')::timestamptz'
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT COALESCE((SELECT MAX(id) FROM {table}), 0) AS max_id, "
            f"EXISTS(SELECT 1 FROM {table}) AS has_rows"
        )
        wm_row = cur.fetchone() or {}
        watermark = (int(wm_row.get("max_id") or 0), bool(wm_row.get("has_rows")))
        with _SUMMARY_METRICS_CACHE_LOCK:
            entry = _SUMMARY_METRICS_CACHE.get(cache_key)
            if entry and entry[1] == watermark and (now_mono - entry[0]) < _SUMMARY_METRICS_CACHE_TTL:
                return dict(entry[2])
        cur.execute(
            f"""
            SELECT
                COALESCE(SUM("total_bytes"), 0) AS total_observed_bytes,
                COALESCE(SUM("total_bytes") FILTER (
                    WHERE {time_expr} >= %s AND {time_expr} < %s
                ), 0) AS today_observed_bytes,
                COUNT(*) FILTER (
                    WHERE {time_expr} >= %s AND {time_expr} < %s
                    AND "source" <> 'protocol_http'
                ) AS today_observed_browser_records,
                COUNT(*) FILTER (
                    WHERE {time_expr} >= %s AND {time_expr} < %s
                ) AS today_observed_request_records,
                COUNT(*) FILTER (
                    WHERE {time_expr} >= %s AND {time_expr} < %s
                    AND "source" = 'protocol_http'
                ) AS today_observed_protocol_records
              FROM {table}
             WHERE "availability" = %s
            """,
            (day_start_utc, day_end_utc, day_start_utc, day_end_utc,
             day_start_utc, day_end_utc, day_start_utc, day_end_utc, "available"),
        )
        traffic = cur.fetchone()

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
