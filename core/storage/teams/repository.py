# -*- coding: utf-8 -*-
"""Team 事务仓储；远端请求由执行层完成，持久 outbox 保证受理可恢复。"""
from __future__ import annotations

import json
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone

from psycopg.rows import dict_row

from core.storage import postgres, records
from core.storage.teams.schema import init, ensure_schema, reset_ready
from core.teams.errors import TeamError

UNSET = object()
ACTIVE_STATUSES = frozenset({"queued", "running", "waiting", "cancelling", "settling", "stopping"})


def table(name):
    return postgres.qualified(name)


def _connection(conn=None):
    return nullcontext(conn) if conn is not None else postgres.connect(row_factory=dict_row)


@contextmanager
def transaction():
    """业务事务的唯一持久提交边界；调用方可以同时写入原生 Task/Run。"""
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


def _lock_account(conn, account_id):
    # 同一个账号的跨工作区业务占用先串行，再取得 Team 行锁，避免跨 Team 写入竞态。
    records.advisory_xact_lock(conn, f"team-account:{postgres.schema_name()}:{int(account_id)}")


def _require_team(conn, team_id, *, lock=False):
    row = _one(conn, f"SELECT * FROM {table('team_workspaces')} WHERE id=%s" +
               (" FOR UPDATE" if lock else ""), (int(team_id),))
    if row is None:
        _error("team_not_found", "Team 不存在", status=404)
    return row


def _claim_ownership(conn, account_id, team_id, *, kind, invitation_id=None):
    _lock_account(conn, account_id)
    if _unlinked_email_conflict(conn, account_id, team_id=team_id):
        return False
    conflict = _one(conn, f"""
        SELECT team_id FROM {table('team_account_ownership')} WHERE account_id=%s AND team_id<>%s
        UNION ALL SELECT id AS team_id FROM {table('team_workspaces')}
          WHERE manager_account_id=%s AND id<>%s
        UNION ALL SELECT team_id FROM {table('team_members')}
          WHERE account_id=%s AND team_id<>%s AND membership_state='joined'
        UNION ALL SELECT team_id FROM {table('team_invitations')}
          WHERE account_id=%s AND team_id<>%s
            AND (active OR invitation_state='pending' OR membership_state='joined' OR seat_reserved OR
              execution_status IN ('queued','running','waiting','cancelling','settling','stopping'))
        LIMIT 1
    """, (int(account_id), int(team_id), int(account_id), int(team_id), int(account_id), int(team_id),
          int(account_id), int(team_id)))
    if conflict:
        return False
    claimed = _one(conn, f"""
        INSERT INTO {table('team_account_ownership')} (account_id,team_id,kind,invitation_id)
        VALUES (%s,%s,%s,%s)
        ON CONFLICT(account_id) DO UPDATE SET kind=EXCLUDED.kind,
          invitation_id=COALESCE(EXCLUDED.invitation_id,{table('team_account_ownership')}.invitation_id),
          absent_complete_count=0,updated_at=now()
        WHERE {table('team_account_ownership')}.team_id=EXCLUDED.team_id RETURNING *
    """, (int(account_id), int(team_id), kind, invitation_id))
    return claimed is not None


def request_receipt(key, *, path, fingerprint, conn=None):
    """先读原回执再验证业务环境；请求键在所有 Team 写接口间唯一。"""
    with _write_connection(conn) as db:
        records.advisory_xact_lock(db, f"team-request:{postgres.schema_name()}:{key}")
        row = _one(db, f"SELECT * FROM {table('team_request_receipts')} WHERE idempotency_key=%s", (str(key),))
        if row and (row["path"] != path or row["fingerprint"] != fingerprint):
            _error("idempotency_conflict", "幂等键已用于其他请求")
        return row


def save_request_receipt(key, *, path, fingerprint, response, status_code, conn=None):
    with _write_connection(conn) as db:
        old = request_receipt(key, path=path, fingerprint=fingerprint, conn=db)
        if old is not None:
            return old
        return _one(db, f"""
            INSERT INTO {table('team_request_receipts')}
            (idempotency_key,path,fingerprint,response_json,status_code)
            VALUES (%s,%s,%s,%s::jsonb,%s) RETURNING *
        """, (str(key), path, fingerprint, _json(response), int(status_code)))


def update_team_runtime(team_id, *, changes, manager_revision=None, conn=None):
    allowed = {"last_sync_status", "permission_verified_at", "permissions", "role"}
    if set(changes) - allowed:
        raise ValueError("运行更新包含未授权字段")
    with _write_connection(conn) as db:
        team = _require_team(db, team_id, lock=True)
        if manager_revision is not None and team["manager_revision"] != int(manager_revision):
            return team
        assignments, values = [], []
        for key, value in changes.items():
            assignments.append(f"{key}=permissions || %s::jsonb" if key == "permissions" else f"{key}=%s")
            values.append(_json(value) if key == "permissions" else value)
        if not assignments:
            return team
        return _one(db, f"UPDATE {table('team_workspaces')} SET {','.join(assignments)},updated_at=now() WHERE id=%s RETURNING *",
                    (*values, int(team_id)))


def update_team_observation(team_id, *, availability=UNSET, last_sync_error=UNSET,
                            latest_sync_task=UNSET, manager_revision=None, conn=None):
    """合并同步核验证据，保留权限字段并拒绝旧管理身份的结果。"""
    with _write_connection(conn) as db:
        team = _require_team(db, team_id, lock=True)
        if manager_revision is not None and team["manager_revision"] != int(manager_revision):
            return team
        permissions = dict(team["permissions"] or {})
        if availability is not UNSET:
            previous = permissions.get("availability") or {}
            previous_at = permissions.get("availability_observed_at") or previous.get("checked_at")
            observed_at = (availability or {}).get("checked_at")
            if previous_at and observed_at:
                old_time = datetime.fromisoformat(str(previous_at).replace("Z", "+00:00"))
                new_time = datetime.fromisoformat(str(observed_at).replace("Z", "+00:00"))
                if new_time < old_time:
                    return team
            if observed_at:
                permissions["availability_observed_at"] = observed_at
            # 成员已退出后可能无法再次取证，保留原停用证据及其真实核验时间。
            if previous.get("status") == "deactivated" and (availability or {}).get("status") == "unknown":
                availability = previous
            permissions["availability"] = availability
        if last_sync_error is not UNSET:
            permissions["last_sync_error"] = last_sync_error
        if latest_sync_task is not UNSET:
            permissions["latest_sync_task"] = latest_sync_task
        return update_team_runtime(
            team_id, changes={"permissions": permissions},
            manager_revision=manager_revision, conn=db,
        )


def apply_member_role_receipt(team_id, member_id, *, remote_user_id, role,
                              manager_account_id, manager_revision, workspace_id,
                              checked_at, task_id, run_id, conn=None):
    """只更新已核验成员角色，保持完整同步快照与数量的原有含义。"""
    if role not in {"owner", "admin", "member"}:
        _error("parameter_invalid", "目标成员角色无效", status=422)
    at = (datetime.fromisoformat(checked_at.replace("Z", "+00:00"))
          if isinstance(checked_at, str) else checked_at)
    if at is None or at.tzinfo is None:
        raise ValueError("角色核验时间必须包含时区")
    with _write_connection(conn) as db:
        team = _require_team(db, team_id, lock=True)
        member = get_member(team_id, member_id, conn=db, for_update=True)
        if member is None:
            _error("team_role_change_member_missing", "目标成员不存在", status=404)
        if (team["manager_revision"] != int(manager_revision)
                or team["manager_account_id"] != int(manager_account_id)):
            return member
        if workspace_id != team["workspace_id"]:
            _error("team_workspace_mismatch", "角色回执工作区不符")
        if member["remote_user_id"] != remote_user_id:
            _error("team_role_change_target_changed", "远端成员身份发生变化")
        if member["last_verified_at"] is not None and at < member["last_verified_at"]:
            return member
        return _one(db, f"""
            UPDATE {table('team_members')} SET role=%s,last_verified_at=%s,
                last_task_id=%s,last_run_id=%s,execution_status='success',updated_at=now()
            WHERE team_id=%s AND id=%s RETURNING *
        """, (role, at, task_id, run_id, int(team_id), int(member_id)))


def put_auth_context(team_id, account_id, *, workspace_id, identity_ref, encrypted_context, verified_at=None, conn=None):
    with _write_connection(conn) as db:
        team = _require_team(db, team_id)
        if workspace_id != team["workspace_id"]:
            _error("team_workspace_mismatch", "认证工作区不符")
        return _one(db, f"""
            INSERT INTO {table('team_auth_contexts')}
              (team_id,account_id,workspace_id,identity_ref,encrypted_context,verified_at)
            VALUES (%s,%s,%s,%s,%s,%s)
            ON CONFLICT(account_id,team_id) DO UPDATE SET
              identity_ref=EXCLUDED.identity_ref,encrypted_context=EXCLUDED.encrypted_context,
              verified_at=EXCLUDED.verified_at,revision={table('team_auth_contexts')}.revision+1,updated_at=now()
            RETURNING *
        """, (int(team_id), int(account_id), workspace_id, identity_ref, encrypted_context, verified_at))


def get_auth_context(team_id, account_id, *, conn=None):
    with _connection(conn) as db:
        return _one(db, f"SELECT * FROM {table('team_auth_contexts')} WHERE team_id=%s AND account_id=%s",
                    (int(team_id), int(account_id)))


def find_auth_context(account_id, workspace_id, *, conn=None):
    with _connection(conn) as db:
        return _one(db, f"SELECT * FROM {table('team_auth_contexts')} WHERE account_id=%s AND workspace_id=%s",
                    (int(account_id), workspace_id))


# 读取实现与写入共享表结构，但不调用初始化，避免 GET 产生 DDL 或投影写入。
from core.storage.teams.reads import (  # noqa: E402
    get_team, list_teams, get_member, list_members, list_invitations, get_invitation,
    get_account_states, get_account_memberships, find_member_leave_receipt,
)
from core.storage.teams.joins import (  # noqa: E402
    prepare_external_invitation,
    create_join_request, create_retry_join_request, get_join_request, update_join_request, list_join_items, get_pending_join_items,
    accept_join_item, accept_join_window, mark_join_item, get_capacity, reserve_capacity,
    update_invitation, start_invitation_execution, apply_sync_snapshot, save_execution_receipt,
    apply_member_leave_receipt,
    summarize_join_execution,
)
from core.storage.teams.outbox_queue import (  # noqa: E402
    _task_and_outbox, enqueue_outbox, claim_outbox, complete_outbox, release_outbox,
)
from core.storage.teams.workspace_writes import (  # noqa: E402
    create_probe, get_probe, update_probe, bind_team, patch_team, delete_team,
    _validate_probe, _claim_ownership_available, _unlinked_email_conflict,
)
