"""代理租约筛选值及其缓存失效。"""
from __future__ import annotations

import threading
import time
from copy import deepcopy

from psycopg.rows import dict_row

from core.storage import postgres as postgres_store
from core.storage import records as record_store

PROXY_LEASES = record_store.PROXY_LEASES


_FILTER_VALUES_CACHE: dict[str, tuple[float, tuple[int, bool], dict[str, list[str]]]] = {}
_FILTER_VALUES_CACHE_LOCK = threading.RLock()
_FILTER_VALUES_CACHE_TTL = 30.0


def clear_filter_values_cache(schema: str | None = None) -> None:
    """清空代理租约筛选值缓存。"""
    with _FILTER_VALUES_CACHE_LOCK:
        if schema is None:
            _FILTER_VALUES_CACHE.clear()
        else:
            _FILTER_VALUES_CACHE.pop(schema, None)


def _invalidate_summary_caches() -> None:
    schema = postgres_store.schema_name()
    clear_filter_values_cache(schema=schema)
    try:
        from core.storage import browser_traffic

        browser_traffic.clear_summary_metrics_cache(schema=schema)
    except Exception:
        pass


def distinct_filter_values() -> dict[str, list[str]]:
    """返回代理表筛选器使用的全库限长去重值。"""
    record_store.init()
    table = postgres_store.qualified(PROXY_LEASES.name)
    schema = postgres_store.schema_name()
    now_mono = time.monotonic()
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT COALESCE((SELECT MAX(id) FROM {table}), 0) AS max_id, "
            f"EXISTS(SELECT 1 FROM {table}) AS has_rows"
        )
        wm_row = cur.fetchone() or {}
        watermark = (int(wm_row.get("max_id") or 0), bool(wm_row.get("has_rows")))
        with _FILTER_VALUES_CACHE_LOCK:
            entry = _FILTER_VALUES_CACHE.get(schema)
            if entry and entry[1] == watermark and (now_mono - entry[0]) < _FILTER_VALUES_CACHE_TTL:
                return deepcopy(entry[2])
        result: dict[str, list[str]] = {}
        for key in ("purpose", "state"):
            cur.execute(
                f"SELECT DISTINCT {postgres_store.quote_identifier(key)} AS value "
                f"FROM {table} WHERE purpose IS DISTINCT FROM 'pool-reserve' "
                f"AND NULLIF(BTRIM({postgres_store.quote_identifier(key)}), '') IS NOT NULL "
                f"ORDER BY value LIMIT %s",
                (500,),
            )
            result[key] = [str(row["value"])[:80] for row in cur.fetchall()]
    with _FILTER_VALUES_CACHE_LOCK:
        _FILTER_VALUES_CACHE[schema] = (now_mono, watermark, deepcopy(result))
    return result
