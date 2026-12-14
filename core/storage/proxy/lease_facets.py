"""代理租约筛选值及其缓存失效。"""
from __future__ import annotations

import threading
import time
from copy import deepcopy

from psycopg.rows import dict_row
from sqlalchemy import func, select

from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.orm.record_entities import record_model
from core.storage.orm.session import orm_session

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
    model = record_model(PROXY_LEASES)
    schema = postgres_store.schema_name()
    now_mono = time.monotonic()
    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        statement = select(func.coalesce(select(func.max(model.id)).scalar_subquery(), 0).label('max_id'),
            select(model.id).exists().label('has_rows'))
        wm_row = session.execute(statement).mappings().one()
        watermark = (int(wm_row.get("max_id") or 0), bool(wm_row.get("has_rows")))
        with _FILTER_VALUES_CACHE_LOCK:
            entry = _FILTER_VALUES_CACHE.get(schema)
            if entry and entry[1] == watermark and (now_mono - entry[0]) < _FILTER_VALUES_CACHE_TTL:
                return deepcopy(entry[2])
        result: dict[str, list[str]] = {}
        for key in ("purpose", "state"):
            field = getattr(model, key)
            statement = select(field).distinct().where(model.purpose.is_distinct_from('pool-reserve'),
                func.nullif(func.btrim(field), '').is_not(None)).order_by(field).limit(500)
            result[key] = [str(value)[:80] for value in session.scalars(statement)]
    with _FILTER_VALUES_CACHE_LOCK:
        _FILTER_VALUES_CACHE[schema] = (now_mono, watermark, deepcopy(result))
    return result
