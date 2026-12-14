# -*- coding: utf-8 -*-
"""Team 事务仓储；远端请求由执行层完成，持久 outbox 保证受理可恢复。"""
from __future__ import annotations

import json
import uuid as uuid
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from datetime import timedelta as timedelta

from psycopg.rows import dict_row

from core.storage import postgres
from core.storage import records as records
from core.storage.teams.auth_contexts import (  # noqa: F401
    find_auth_context,
    get_auth_context,
    put_auth_context,
)
from core.storage.teams.binding_probes import (  # noqa: F401
    _validate_probe,
    create_probe,
    get_probe,
    update_probe,
)
from core.storage.teams.member_actions import (  # noqa: F401
    apply_member_role_receipt,
)
from core.storage.teams.member_removal import (  # noqa: F401
    apply_member_remove_receipt,
    find_member_remove_receipt,
)
from core.storage.teams.request_outbox import (  # noqa: F401
    _task_and_outbox,
    claim_outbox,
    complete_outbox,
    enqueue_outbox,
    release_outbox,
    request_receipt,
    save_request_receipt,
)
from core.storage.teams.schema import ensure_schema as ensure_schema
from core.storage.teams.schema import init
from core.storage.teams.schema import reset_ready as reset_ready
from core.storage.teams.workspace_writes import (  # noqa: F401
    UNSET,
    _claim_ownership,
    _claim_ownership_available,
    _lock_account,
    _require_team,
    _unlinked_email_conflict,
    bind_team,
    delete_team,
    patch_team,
    update_team_observation,
    update_team_runtime,
)
from core.teams.errors import TeamError

ACTIVE_STATUSES = frozenset({"queued", "running", "waiting", "cancelling", "settling", "stopping"})


def table(name):
    return postgres.qualified(name)


def _connection(conn=None):
    return nullcontext(conn) if conn is not None else postgres.connect(row_factory=dict_row)


@contextmanager
def transaction():
    """存储内部及历史测试的兼容事务；生产业务使用 write_scope。"""
    init()
    with _connection() as conn:
        yield conn


def _write_connection(conn=None):
    if conn is not None:
        return nullcontext(conn)
    return transaction()


def _one(conn, sql, values=()):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, values)
        row = cur.fetchone()
        return dict(row) if row is not None else None


def _all(conn, sql, values=()):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, values)
        return [dict(row) for row in cur.fetchall()]


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=_json_default)


def _json_default(value):
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"无法序列化 {type(value).__name__}")


def _now():
    return datetime.now(timezone.utc)


def _error(code, message, *, status=409, **details):
    raise TeamError(code, message, status=status, details=details)


# 读取实现与写入共享表结构，但不调用初始化，避免 GET 产生 DDL 或投影写入。
from core.storage.teams.joins import (  # noqa: E402, F401
    accept_join_item,
    accept_join_window,
    apply_member_leave_receipt,
    apply_sync_snapshot,
    create_join_request,
    create_retry_join_request,
    get_capacity,
    get_join_request,
    get_pending_join_items,
    list_join_items,
    mark_join_item,
    prepare_external_invitation,
    reserve_capacity,
    save_execution_receipt,
    start_invitation_execution,
    summarize_join_execution,
    update_invitation,
    update_join_request,
)
from core.storage.teams.reads import (  # noqa: E402, F401
    find_member_leave_receipt,
    get_account_memberships,
    get_account_states,
    get_invitation,
    get_member,
    get_team,
    list_invitations,
    list_members,
    list_teams,
)


@contextmanager
def write_scope():
    """事务生命周期留在仓储，业务只持有有限领域能力。"""
    from core.storage.teams.work_unit import _scope
    with transaction() as connection, _scope(connection) as capability:
        yield capability
