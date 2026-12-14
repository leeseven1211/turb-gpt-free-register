"""账号清理仓储，使用账号列表的统一范围，不依赖巡检任务。"""
from __future__ import annotations

from core.storage.accounts.query import compile_query
from core.storage import postgres as postgres_store, records as record_store
from sqlalchemy import delete
from sqlalchemy.orm import aliased
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.session import orm_session


def validate_scope(archived):
    """清理必须显式指定归档范围，避免缺省扩大删除范围。"""
    if archived not in ("0", "only", "all"):
        raise ValueError("归档范围必须为 0（未归档）、only（已归档）或 all（全部）")
    return archived


def scope_predicate(archived, plus_scope="all", team_scope="all"):
    """清理操作与账号列表共用归档、套餐和 Team 条件。"""
    validate_scope(archived)
    return compile_query({"archived": archived, "plus_scope": plus_scope, "team_scope": team_scope})


def delete_deactivated(archived, *, plus_scope="all", team_scope="all"):
    """在账号行锁内按最新状态删除；不修改邮箱池与任务审计。"""
    scope, params = scope_predicate(archived, plus_scope, team_scope)
    record_store.init()
    model = aliased(record_model(record_store.ACCOUNTS), name='a')
    where = "(deactivated OR lower(trim(COALESCE(live_check_status,'')))='deactivated')"
    statement = delete(model).where(trusted_clause(f'{where} AND {scope}', params)).returning(model.id).execution_options(
        synchronize_session=False)
    with record_store._connect() as conn, orm_session(conn) as session:
        return len(session.scalars(statement).all())
