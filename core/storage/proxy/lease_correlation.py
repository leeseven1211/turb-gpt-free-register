"""代理租约的任务关联与私有中继恢复资料。"""
from __future__ import annotations

from typing import Any
from sqlalchemy import Text, bindparam, cast, func, update
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.proxy.lease_facets import _invalidate_summary_caches
from core.storage.proxy.lease_reuse import _now
from core.storage.orm.record_entities import record_model
from core.storage.orm.session import orm_session

PROXY_LEASES = record_store.PROXY_LEASES


def _optional_int(value: int | str | None) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    return int(value)


def correlate(
    *,
    lease_id: str,
    account_id: int | str | None = None,
    purpose: str | None = None,
    operation_task_id: int | str | None = None,
    operation_run_id: int | str | None = None,
    registration_job_id: int | str | None = None,
    route_attempt_no: int | str | None = None,
) -> bool:
    """Add missing durable correlation facts without rewriting existing facts.

    Batch leases are reserved before a concrete registration job takes one.
    Binding later is therefore a separate, idempotent update. Each field uses
    ``COALESCE(current, incoming)`` so repeated bind attempts can only add a
    value and cannot repoint historical traffic to another job.
    """
    values: dict[str, Any] = {
        "account_id": _optional_int(account_id),
        "purpose": str(purpose or "").strip()[:80] or None,
        "operation_task_id": _optional_int(operation_task_id),
        "operation_run_id": _optional_int(operation_run_id),
        "registration_job_id": _optional_int(registration_job_id),
        "route_attempt_no": _optional_int(route_attempt_no),
    }
    values = {key: value for key, value in values.items() if value is not None}
    if not values:
        return False
    record_store.init()
    model = record_model(PROXY_LEASES)
    updates = {column: func.coalesce(getattr(model, column), value) for column, value in values.items()}
    updates['updated_at'] = _now()
    statement = update(model).where(model.lease_id == str(lease_id)).values(**updates).execution_options(
        synchronize_session=False)
    with postgres_store.connect() as conn, orm_session(conn) as session:
        updated = session.execute(statement).rowcount > 0
    if updated:
        _invalidate_summary_caches()
    return updated


def bind_browser_relay(*, proxy_url: str, profile_id: str, listen_port: int,
                       blocked_hosts: list[str], lease_id: str | None = None,
                       operation_task_id: int | None = None) -> str | None:
    """把中继恢复元数据附在已有私有租约中，不改变租约状态或复制代理凭据。"""
    if not lease_id and operation_task_id is None:
        return None
    if not profile_id or isinstance(listen_port, bool) or not 1 <= int(listen_port) <= 65535:
        raise ValueError("浏览器中继恢复资料无效")
    clauses, params = ['"proxy_url" = %s'], [str(proxy_url)]
    if lease_id:
        clauses.append('"lease_id" = %s')
        params.append(str(lease_id))
    else:
        clauses.append('"operation_task_id" = %s')
        params.append(int(operation_task_id))
    record_store.init()
    with record_store.transaction() as conn:
        rows = record_store.list_rows(PROXY_LEASES, where=" AND ".join(clauses), params=params,
                                      order_by="id DESC", limit=1, conn=conn)
        if not rows:
            return None
        row = rows[0]
        # 同一 Profile 只有最后一次绑定可恢复；旧租约保留历史、退出恢复清单。
        model = record_model(PROXY_LEASES)
        statement = update(model).where(model.data['browser_relay']['profile_id'].astext == str(profile_id),
            model.id != row['id']).values(data=_closed_relay(model)).execution_options(synchronize_session=False)
        with orm_session(conn) as session:
            session.execute(statement)
        record_store.patch_row(PROXY_LEASES, row["id"], {"browser_relay": {
            "profile_id": str(profile_id), "listen_port": int(listen_port),
            "blocked_hosts": list(blocked_hosts), "open": True,
        }}, conn=conn)
        return str(row["lease_id"])


def close_browser_relay(*, lease_id: str, profile_id: str, listen_port: int) -> None:
    """确认窗口关闭后撤销对应端口恢复资格，不覆盖后续 Profile 新绑定。"""
    record_store.init()
    model = record_model(PROXY_LEASES)
    relay = model.data['browser_relay']
    statement = update(model).where(model.lease_id == str(lease_id), relay['profile_id'].astext == str(profile_id),
        relay['listen_port'].astext == str(listen_port)).values(data=_closed_relay(model)).execution_options(
            synchronize_session=False)
    with postgres_store.connect() as conn, orm_session(conn) as session:
        session.execute(statement)


def _closed_relay(model):
    return func.jsonb_set(model.data, cast(['browser_relay', 'open'], ARRAY(Text)),
                          bindparam('closed_relay', False, type_=JSONB))


def private_browser_relays(profile_id: str | None = None) -> list[dict[str, Any]]:
    """仅供本机窗口恢复读取；普通租约列表不选择此 JSONB 或 proxy_url。"""
    where = "data->'browser_relay'->>'open' = 'true'"
    params = []
    if profile_id is not None:
        where += " AND data->'browser_relay'->>'profile_id' = %s"
        params.append(str(profile_id))
    return record_store.list_rows(PROXY_LEASES, where=where, params=params, order_by="id DESC", limit=10000)
