"""代理业务租约的列表、关联状态和精确计数。"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from psycopg.rows import dict_row
from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.orm.operation_entities import OperationRun, OperationTask
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.session import orm_session

PROXY_LEASES = record_store.PROXY_LEASES
LEASE_WINDOWS = frozenset({"all", "1h", "24h", "7d"})


_PAGE_COLUMNS = (
    "p.id",
    "p.lease_id",
    "p.provider",
    "p.endpoint",
    "p.exit_ip",
    "p.region",
    "p.state",
    "p.acquired_at",
    "p.expires_at",
    "p.recent_until",
    "p.released_at",
    "p.batch_id",
    "p.job_id",
    "p.account_id",
    "p.purpose",
    "p.operation_task_id",
    "p.operation_run_id",
    "p.registration_job_id",
    "p.route_attempt_no",
    "p.release_reason",
    "p.created_at",
    "p.updated_at",
)


def _relation_exists(cur, table_name: str) -> bool:
    cur.execute(
        "SELECT to_regclass(%s) AS relation_name",
        (f"{postgres_store.schema_name()}.{table_name}",),
    )
    return bool(cur.fetchone()["relation_name"])


def _lease_window_cutoff(window: str | None) -> datetime | None:
    value = str(window or "all").strip().lower()
    if value not in LEASE_WINDOWS:
        raise ValueError("线路时间范围必须是 all、1h、24h 或 7d")
    hours = {"1h": 1, "24h": 24, "7d": 24 * 7}.get(value)
    # 代理租约时间历史上按北京时间本地无时区 ISO 字符串保存，筛选沿用该表示。
    return datetime.now() - timedelta(hours=hours) if hours else None


def _lease_where(
    *,
    view: str,
    window: str = "all",
    state: str = "all",
    purpose: str = "",
    search: str = "",
) -> tuple[str, list[Any]]:
    # 独立代理池的 leased 锚点只用于库存去重，不是业务任务租约。
    # 使用 IS DISTINCT FROM 保留旧记录中 purpose 为 NULL 的线路。
    conditions: list[str] = ["p.purpose IS DISTINCT FROM 'pool-reserve'"]
    params: list[Any] = []
    if view == "current":
        conditions.append("p.state IN ('pending', 'leased', 'shared_pending', 'shared_leased', 'pool_leased')")
    elif view == "history":
        conditions.append("p.state NOT IN ('pending', 'leased', 'shared_pending', 'shared_leased', 'pool_leased')")
    else:
        raise ValueError("代理租约视图必须是 current 或 history")
    state_value = str(state or "all").strip().lower()[:40]
    if state_value and state_value != "all":
        conditions.append("p.state = %s")
        params.append(state_value)
    purpose_value = str(purpose or "").strip()[:80]
    if purpose_value and purpose_value.lower() != "all":
        conditions.append("p.purpose = %s")
        params.append(purpose_value)
    search_value = str(search or "").strip()[:160]
    if search_value:
        pattern = f"%{search_value}%"
        conditions.append(
            "(" + " OR ".join(
                f"CAST(p.{column} AS TEXT) ILIKE %s"
                for column in (
                    "lease_id", "provider", "endpoint", "exit_ip", "account_id", "purpose",
                    "operation_task_id", "operation_run_id", "registration_job_id",
                )
            ) + ")"
        )
        params.extend([pattern] * 9)
    cutoff = _lease_window_cutoff(window)
    if cutoff is not None:
        conditions.append(
            "(NULLIF(p.acquired_at, '')::timestamp >= %s "
            "OR NULLIF(p.released_at, '')::timestamp >= %s)"
        )
        params.extend([cutoff, cutoff])
    return " AND ".join(conditions), params


def _page_query(
    cur,
    *,
    view: str,
    window: str = "all",
    state: str = "all",
    purpose: str = "",
    search: str = "",
) -> tuple[Any, list[Any], str]:
    """Build a secret-free page projection from PostgreSQL facts.

    The optional joins are discovered from the current test/runtime schema so
    a partially migrated process can still inspect persisted proxy leases.
    No ``proxy_url`` or JSONB payload is selected here.
    """
    lease = aliased(record_model(PROXY_LEASES), name='p')
    columns = [getattr(lease, key.removeprefix('p.')) for key in _PAGE_COLUMNS]
    joins = []
    if _relation_exists(cur, "operation_tasks"):
        task = aliased(OperationTask, name='ot')
        joins.append((task, task.id == lease.operation_task_id))
        columns.extend((task.task_type.label('operation_task_type'), task.status.label('operation_task_status')))
    if _relation_exists(cur, "operation_runs"):
        run = aliased(OperationRun, name='op_run')
        joins.append((run, run.id == lease.operation_run_id))
        columns.extend((run.run_no.label('operation_run_no'), run.status.label('operation_run_status')))
    if _relation_exists(cur, "registration_jobs"):
        job = aliased(record_model(record_store.JOBS), name='reg_job')
        joins.append((job, job.id == lease.registration_job_id))
        columns.extend((job.job_uuid.label('registration_job_uuid'), job.status.label('registration_job_status')))
    where, params = _lease_where(
        view=view,
        window=window,
        state=state,
        purpose=purpose,
        search=search,
    )
    statement = select(*columns).select_from(lease)
    for model, condition in joins:
        statement = statement.outerjoin(model, condition)
    return statement.where(trusted_clause(where, params)).order_by(lease.id.desc()), params, where


def _safe_page_row(row: dict) -> dict[str, Any]:
    from core.proxy.provider import mask_endpoint

    out = {key: row.get(key) for key in row.keys() if key not in {"id", "endpoint", "exit_ip"}}
    out["endpoint"] = mask_endpoint(row.get("endpoint"))
    # 只有代理页面允许展示完整出口 IP，投影仍然排除带凭据的代理地址。
    out["exit_ip"] = row.get("exit_ip")
    out["id"] = row.get("id")
    return out


def list_page(
    *,
    view: str = "current",
    limit: int = 200,
    offset: int = 0,
    window: str = "all",
    state: str = "all",
    purpose: str = "",
    search: str = "",
) -> list[dict[str, Any]]:
    """Return a persisted, credential-free proxy page projection."""
    items, _ = list_page_with_total(
        view=view,
        limit=limit,
        offset=offset,
        window=window,
        state=state,
        purpose=purpose,
        search=search,
    )
    return items


def list_page_with_total(
    *,
    view: str = "current",
    limit: int = 200,
    offset: int = 0,
    window: str = "all",
    state: str = "all",
    purpose: str = "",
    search: str = "",
) -> tuple[list[dict[str, Any]], int]:
    """在同一事务快照内读取代理页面和筛选后总数。"""
    record_store.init()
    page_limit = max(1, min(500, int(limit or 200)))
    page_offset = max(0, int(offset or 0))
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        # 列表和总数必须读取同一数据库快照，避免租约变化造成页数与总数不一致。
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        statement, params, where = _page_query(
            cur,
            view=view,
            window=window,
            state=state,
            purpose=purpose,
            search=search,
        )
        lease = aliased(record_model(PROXY_LEASES), name='p')
        count = select(func.count()).select_from(lease).where(trusted_clause(where, params))
        with orm_session(conn) as session:
            items = [_safe_page_row(dict(row)) for row in session.execute(
                statement.limit(page_limit).offset(page_offset)).mappings()]
            total = int(session.scalar(count))
        return items, total


def count_leases(
    *,
    view: str | None = None,
    window: str = "all",
    state: str = "all",
    purpose: str = "",
    search: str = "",
    acquired_since: datetime | None = None,
    acquired_before: datetime | None = None,
) -> int:
    """按页面使用的限长筛选条件统计持久化租约。"""
    record_store.init()
    if acquired_since is not None or acquired_before is not None:
        conditions = ["p.purpose IS DISTINCT FROM 'pool-reserve'"]
        params: list[Any] = []
        if acquired_since is not None:
            conditions.append("NULLIF(p.acquired_at, '')::timestamp >= %s")
            params.append(acquired_since)
        if acquired_before is not None:
            conditions.append("NULLIF(p.acquired_at, '')::timestamp < %s")
            params.append(acquired_before)
        where = " AND ".join(conditions)
    else:
        if view is None:
            raise ValueError("统计线路总数需要指定视图或获取时间范围")
        where, params = _lease_where(
            view=view,
            window=window,
            state=state,
            purpose=purpose,
            search=search,
        )
    lease = aliased(record_model(PROXY_LEASES), name='p')
    statement = select(func.count()).select_from(lease).where(trusted_clause(where, params))
    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        return int(session.scalar(statement))
