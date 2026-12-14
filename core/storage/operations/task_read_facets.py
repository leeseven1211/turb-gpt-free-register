"""任务列表分面查询及缓存。"""
from __future__ import annotations

import contextvars
from contextlib import contextmanager
from copy import deepcopy
import threading
import time
from typing import Any
from core.storage import postgres as postgres_store
from core.storage.operations.result_projection import public_result_status_sql
from core.storage.operations import common as _common
from core.storage.operations.task_read_filters import (
    _operation_facet_label,
    _operation_task_where,
)
from core.storage.operations.task_read_run_selection import (
    _operation_task_current_run_relation_sql,
    _operation_task_query_base,
)
from sqlalchemy import func, select
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_commands import first
from core.storage.orm.record_statements import trusted_clause


_OPERATION_FACET_CACHE: dict[tuple, tuple[float, tuple, dict]] = {}


_OPERATION_FACET_CACHE_LOCK = threading.RLock()


_OPERATION_FACET_CACHE_MAX = 64


_OPERATION_FACET_CACHE_TTL = 10.0


_USE_OPERATION_FACET_CACHE: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "_use_operation_facet_cache",
    default=False,
)


@contextmanager
def operation_facet_cache_scope(enabled: bool = True):
    """在统一查询入口内启用带水位校验的分面缓存，隔离直接 SQL 计划检查。"""
    token = _USE_OPERATION_FACET_CACHE.set(bool(enabled))
    try:
        yield
    finally:
        _USE_OPERATION_FACET_CACHE.reset(token)


def clear_facet_cache() -> None:
    """清空任务中心分面缓存。"""
    with _OPERATION_FACET_CACHE_LOCK:
        _OPERATION_FACET_CACHE.clear()


def _operation_facets_watermark(cur) -> tuple:
    """用仅走索引的轻量聚合生成分面缓存水位，避免对任务/运行表做顺序扫描。"""
    active = ("queued", "running", "waiting", "stopping", "cancelling", "settling")
    values = (
        select(func.max(Task.id)).scalar_subquery(),
        select(func.count()).select_from(Task).where(trusted_clause("task_deleted_by_user IS FALSE")).scalar_subquery(),
        select(func.count()).select_from(Task).where(Task.status.in_(active)).scalar_subquery(),
        select(func.max(Run.id)).scalar_subquery(),
        select(func.count()).select_from(Run).where(Run.status.in_(active)).scalar_subquery(),
    )
    names = ("max_task_id", "visible_tasks", "active_tasks", "max_run_id", "active_runs")
    row = first(cur.connection, select(*(func.coalesce(value, 0).label(name) for name, value in zip(names, values)))) or {}
    return (
        int(row.get("max_task_id") or 0),
        int(row.get("visible_tasks") or 0),
        int(row.get("active_tasks") or 0),
        int(row.get("max_run_id") or 0),
        int(row.get("active_runs") or 0),
    )


def _prepare_facets(*, filters, include_facets, public_status, requested_status_expression, run_count_expression):
    public_status_expression = public_result_status_sql(
        "COALESCE(r.effective_status, t.status)", "r.result_summary",
        requested_status_expression=requested_status_expression,
    )
    public_target_expression = public_result_status_sql(
        "t.target_status", "r.result_summary", requested_status_expression=requested_status_expression,
    )
    facet_specs = (
        ("task_type", "t.task_type", "task_type"),
        ("status", public_status_expression if public_status else "COALESCE(r.effective_status, t.status)", "status"),
        ("target_status", public_target_expression if public_status else "t.target_status", "target_status"),
        (
            "stage",
            "LOWER(COALESCE(r.effective_progress_stage, CASE WHEN r.effective_status='queued' THEN 'queued' ELSE t.current_stage END, ''))",
            "stage",
        ),
        (
            "run_count",
            f"CASE WHEN {run_count_expression} >= 4 "
            f"THEN '4+' ELSE CAST({run_count_expression} AS TEXT) END",
            "run_count",
        ),
    )
    facets: dict[str, list[dict[str, Any]]] = {}
    facet_columns = []
    facet_values = []
    facet_counts = []
    facet_rows = []
    facet_query_params = []
    facet_dimensions = frozenset(name for name, _, _ in facet_specs)
    for facet_name, expression, exclude in (facet_specs if include_facets else ()):
        facet_where, facet_params = _operation_task_where(
            **filters, only=facet_dimensions, exclude=exclude,
        )
        # 每个分面只排除自身的筛选条件。公共条件在候选查询上执行一次。
        facet_columns.extend((f"{expression} AS value_{facet_name}",
                              f"({' AND '.join(facet_where) or 'TRUE'}) AS matches_{facet_name}"))
        facet_values.append(f"value_{facet_name}")
        facet_counts.append(f"COUNT(*) FILTER (WHERE matches_{facet_name}) AS count_{facet_name}")
        facet_rows.append(f"({facet_name!r},candidate.value_{facet_name},candidate.count_{facet_name})")
        facet_query_params.extend(facet_params)
        facets[facet_name] = []
    shared_where, shared_params = (
        _operation_task_where(**filters, only=frozenset(filters) - facet_dimensions | {"visibility"})
        if facet_rows else ([], [])
    )
    return facets, facet_columns, facet_values, facet_counts, facet_rows, facet_query_params, shared_where, shared_params


def _load_facets(cur, facets, *, filters, public_status, filter_run_fields, facet_columns,
                 facet_values, facet_counts, facet_rows, facet_query_params, shared_where, shared_params):
    use_facet_cache = _USE_OPERATION_FACET_CACHE.get()
    cached_hit = None
    facet_cache_key = None
    watermark = None
    now_mono = 0.0
    if use_facet_cache:
        facet_cache_key = (
            postgres_store.schema_name(),
            bool(public_status),
            tuple(sorted(
                (k, str(v))
                for k, v in filters.items()
                if k not in {"run_count_expression", "requested_status_expression", "public_status"} and v not in ("", None)
            )),
        )
        watermark = _operation_facets_watermark(cur)
        now_mono = time.monotonic()
        with _OPERATION_FACET_CACHE_LOCK:
            entry = _OPERATION_FACET_CACHE.get(facet_cache_key)
            if entry and entry[1] == watermark and (now_mono - entry[0]) < _OPERATION_FACET_CACHE_TTL:
                cached_hit = deepcopy(entry[2])
    if cached_hit is not None:
        facets = cached_hit
    else:
        candidate_from = _operation_task_query_base(
            include_current_run=True, include_run_count=False, facet_cte=True,
            prefer_latest=public_status,
        )
        # 同时计算各分面的命中次数，聚合后展开，避免每个历史任务产生五行；
        # run_count 已在 facet_current_runs 同一趟排序中用窗口函数算出，不再二次扫描 Run 表。
        cur.execute(
            f"WITH facet_current_runs AS MATERIALIZED ("
            f"{_operation_task_current_run_relation_sql(fields=filter_run_fields, include_run_count=True, prefer_latest=public_status)}), "
            f"facet_candidates AS MATERIALIZED (SELECT {','.join(facet_columns)} "
            f"{candidate_from} WHERE {' AND '.join(shared_where)}), "
            f"facet_groups AS (SELECT {','.join(facet_values)},{','.join(facet_counts)} "
            f"FROM facet_candidates GROUP BY {','.join(facet_values)}) "
            f"SELECT expanded.facet,expanded.value,SUM(expanded.count)::bigint AS count "
            f"FROM facet_groups candidate CROSS JOIN LATERAL "
            f"(VALUES {','.join(facet_rows)}) expanded(facet,value,count) "
            f"WHERE expanded.count > 0 AND NULLIF(expanded.value,'') IS NOT NULL "
            f"GROUP BY 1,2 ORDER BY 1,2", [*facet_query_params, *shared_params])
        for row in cur.fetchall():
            name = str(row["facet"])
            facets[name].append({"value": str(row["value"] or ""), "count": int(row["count"] or 0),
                                 **_operation_facet_label(name, row['value'])})
        if use_facet_cache and facet_cache_key is not None and watermark is not None:
            with _OPERATION_FACET_CACHE_LOCK:
                if len(_OPERATION_FACET_CACHE) >= _OPERATION_FACET_CACHE_MAX:
                    _OPERATION_FACET_CACHE.pop(next(iter(_OPERATION_FACET_CACHE)))
                _OPERATION_FACET_CACHE[facet_cache_key] = (
                    now_mono, watermark, deepcopy(facets),
                )
    return facets
