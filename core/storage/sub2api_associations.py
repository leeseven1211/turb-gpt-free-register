"""Sub2API 远端删除记录与关联写入事务的兼容入口。"""

from __future__ import annotations

import json
from sqlalchemy import any_, func, literal, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import aliased
from core.storage.orm.domain_commands import all_rows, columns, equal, execute, json_value, one
from core.storage.orm.integration_entities import Sub2apiJob as Job, Sub2apiDisconnection as Deleted
from core.storage.orm.domain_entities import Sub2apiRepair as Repair


from psycopg.errors import LockNotAvailable
from psycopg.rows import dict_row

from core.storage import postgres, records
from core.storage.sub2api_association_reads import (
    _association_targets,
    _target,
    association_policy as association_policy,
    automatic_confirmation_allowed as automatic_confirmation_allowed,
    cancelled_replacement_targets as cancelled_replacement_targets,
    deleted_job_sql as deleted_job_sql,
    deleted_targets,
    job_is_deleted as job_is_deleted,
    job_target,
    legacy_target_owned,
    list_association_targets as list_association_targets,
    table,
)
from core.storage.sub2api_repair_ownership import association_refs, credential_scope, job_binding_matches, verified_job_refs


REMOTE_DELETED = "sub2api_remote_deleted"
REMOTE_DELETED_MESSAGE = "Sub2API 远端目标已删除，已解除关联"


def initialize(cur):
    cur.execute(f"""CREATE TABLE IF NOT EXISTS {table()} (
        credential_id BIGINT NOT NULL, backend TEXT NOT NULL, remote_account_id BIGINT NOT NULL,
        deleted_at TIMESTAMPTZ NOT NULL DEFAULT now(), restored_at TIMESTAMPTZ,
        PRIMARY KEY(credential_id,backend,remote_account_id))""")


def mark_jobs_disconnected(cur, job_ids):
    from core.storage import sub2api

    execute(cur.connection, update(Job).where(Job.id == any_(job_ids)).values(status="disconnected", stage="remote_deleted",
        error_code=REMOTE_DELETED, error=REMOTE_DELETED_MESSAGE, dispatch_requested=False, updated_at=func.now()))


def _object(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return dict(value) if isinstance(value, dict) else {}


def _queue_lock(cur, credential_id, backend):
    from core.storage import sub2api

    cur.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0)) AS acquired",
                (sub2api._table() + str(credential_id) + backend,))
    return bool(cur.fetchone()["acquired"])


def disconnect_target(credential_id, backend, remote_account_id, *, generation=None, run_id=None, fence=None):
    """将已经证实删除的原目标收口，并保留其他目标和历史。"""
    from core.storage import sub2api
    from core.storage.operations import store as operation

    credential_id, remote_account_id = _target(credential_id), _target(remote_account_id)
    if not credential_id or not remote_account_id or not str(backend).strip() or (fence and not run_id):
        return False
    sub2api.init()
    operation.init()
    try:
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            return _disconnect(conn, cur, credential_id, backend, remote_account_id, generation, run_id, fence)
    except (LockNotAvailable, PermissionError):
        return False


def _disconnect(conn, cur, credential_id, backend, remote_id, generation, run_id, fence):
    from core.storage import sub2api
    from core.storage.operations import store as operation

    snapshot = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn)
    if not snapshot:
        return False
    email = str(snapshot.get("email") or "").strip().casefold()
    account = records.get_row_by(records.ACCOUNTS, "email", email, lower=True, conn=conn) if email else None
    account_id = account["id"] if account else None
    if account_id:
        cur.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0)) AS acquired",
                    (sub2api._repair_lock_key(backend, account_id),))
        if not cur.fetchone()["acquired"]:
            return False
    if run_id:
        cur.execute(f"SELECT account_id,status,cancel_requested_at FROM {operation._table('operation_runs')} "
                    "WHERE id=%s FOR UPDATE NOWAIT", (run_id,))
        run = cur.fetchone()
        if (not run or not account_id or run["account_id"] != account_id or run["cancel_requested_at"]
                or run["status"] in {"cancelled", "cancelling", "stopping", "stopped", "terminated"}):
            return False
        if fence:
            operation.fence_execution(cur, run_id, execution_id=fence["execution_id"], lease_token=fence["lease_token"])
    if account_id:
        account = records.get_row(records.ACCOUNTS, account_id, conn=conn, for_update=True)
        if not account or str(account.get("email") or "").strip().casefold() != email:
            return False
        # Run 和租约创建会先锁账号。只读核验不能盖过其间提交的上传或同步。
        cur.execute(f"""SELECT EXISTS (
            SELECT 1 FROM {operation._table('operation_runs')}
            WHERE account_id=%s AND resource_family='openai_interactive'
              AND status=ANY(%s) AND id<>%s
        ) OR EXISTS (
            SELECT 1 FROM {operation._table('account_operation_leases')}
            WHERE account_id=%s AND resource_family='openai_interactive'
              AND expires_at>now() AND run_id<>%s
        ) AS busy""", (account_id, list(sub2api.ACTIVE), run_id or 0, account_id, run_id or 0))
        if cur.fetchone()["busy"]:
            return False
    credential = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn, for_update=True)
    content = (credential or {}).get("content")
    if (not isinstance(content, dict) or not email or str(content.get("email") or "").strip().casefold() != email
            or (generation is not None and sub2api.credential_generation(content) != generation)
            or not _queue_lock(cur, credential_id, backend)):
        return False

    jobs = [row for row in all_rows(conn, select(*columns(Job)).where(equal(Job.backend, backend),
        or_(equal(Job.credential_id, credential_id), Job.credential_id.is_(None) & equal(Job.filename, credential["filename"]) &
            (func.lower(func.btrim(Job.email)) == email))).order_by(Job.id).with_for_update(nowait=True))
        if job_binding_matches(row, credential)]
    matching = [row for row in jobs if remote_id in (row["target_key"], row["remote_account_id"])]
    if run_id and not any(row["run_id"] == run_id
                          and row["generation"] == sub2api.credential_generation(content)
                          and row["status"] in sub2api.ACTIVE for row in matching):
        return False

    repair_table = postgres.qualified("sub2api_monitor_repairs")
    repair_data = {}
    if account_id:
        row = one(conn, select(Repair.data).where(equal(Repair.backend, backend), equal(Repair.account_id, account_id)).with_for_update(nowait=True))
        repair_data = dict((row or {}).get("data") or {})
    targets, _ = sub2api._repair_targets(repair_data)
    deleted = deleted_targets(cur, credential_id, backend)
    credential_backend = credential.get("sub2api_backend_identity")
    same_credential_target = _target(credential.get("sub2api_account_id")) == remote_id
    owned_repair_target = remote_id in targets and (credential_id, remote_id) in association_refs(
        cur, backend, credential_id=credential_id,
    )
    owned_target = owned_repair_target or (credential_id, remote_id) in verified_job_refs(
        cur, backend, credential_id=credential_id, include_cancelled=True,
    )
    credential_matches = same_credential_target and credential_backend == backend and (owned_target or remote_id in deleted)
    extra_value = (account or {}).get("extra_json")
    extra = _object(extra_value)
    extra_backend = extra.get("sub2api_backend_identity")
    same_extra_target = _target(extra.get("sub2api_account_id")) == remote_id
    needs_legacy_proof = (same_credential_target and not credential_backend) or (
        same_extra_target and not extra_backend and not same_credential_target
    )
    legacy_owned = owned_target and needs_legacy_proof and legacy_target_owned(
        cur, credential_id, account_id, backend, remote_id,
    )
    extra_matches = same_extra_target and (
        (extra_backend == backend and (credential_matches or owned_target))
        or (not extra_backend and (credential_matches or legacy_owned))
    )
    if not (owned_target or credential_matches or extra_matches or remote_id in deleted):
        return False

    execute(conn, insert(Deleted).values(credential_id=credential_id, backend=backend, remote_account_id=remote_id).on_conflict_do_nothing())
    # 无远端 ID 的旧自动补传也不能借新代际再次泛导入。
    obsolete = [row["id"] for row in jobs if (
        remote_id in (row["target_key"], row["remote_account_id"]) or
        (job_target(row) is None and row["status"] in (*sub2api.ACTIVE, "pending", "blocked_backend"))
    )]
    if obsolete:
        mark_jobs_disconnected(cur, obsolete)
    legacy_ids = [row["id"] for row in matching if row["credential_id"] is None]
    if legacy_ids:
        current = aliased(Job)
        occupied = select(current.id).where(equal(current.credential_id, credential_id), current.backend == Job.backend,
            current.target_key == Job.target_key).exists()
        execute(conn, update(Job).where(Job.id == any_(legacy_ids), ~occupied).values(credential_id=credential_id))
    clear_primary = credential_matches or (same_credential_target and not credential_backend and legacy_owned)
    remaining_targets = [value for value in targets if value != remote_id]
    changes = {}
    if not (credential_backend and credential_backend != backend):
        adopted = {**deleted, remote_id: True}
        if not _association_targets(cur, credential_id, backend, adopted):
            changes["sub2_sync_error"] = f"{REMOTE_DELETED}: {REMOTE_DELETED_MESSAGE}"
    if clear_primary or changes:
        records.patch_row(
            records.CODEX_CREDENTIALS, credential_id, changes, conn=conn,
            remove_data_keys=("sub2api_account_id", "sub2api_backend_identity") if clear_primary else (),
        )
    if extra_matches:
        extra.pop("sub2api_account_id", None)
        extra.pop("sub2api_backend_identity", None)
        records.patch_row(records.ACCOUNTS, account_id, {
            "extra_json": json.dumps(extra, ensure_ascii=False) if isinstance(extra_value, str) else extra,
        }, conn=conn)
    if account_id:
        removed = set(repair_data.get("disconnected_targets") or [])
        repair_data.update(disconnected_targets=sorted(removed | {remote_id}), remote_account_ids=remaining_targets)
        if not remaining_targets:
            repair_data.update(stage="disconnected", last_code=REMOTE_DELETED,
                               manual_requested=False, run_id=None, task_id=None)
        statement = insert(Repair).values(backend=backend, account_id=account_id,
            data=json.loads(json.dumps(repair_data, ensure_ascii=False)))
        execute(conn, statement.on_conflict_do_update(index_elements=[Repair.backend, Repair.account_id],
            set_={"data": statement.excluded.data, "updated_at": func.now()}))
    return True


def restore_manual_association(conn, *, credential_id, backend, generation, remote_account_id):
    """用手动上传确认的新 ID 恢复关联，上传计数由调用方写入。"""
    from core.storage import sub2api

    credential_id, remote_account_id = _target(credential_id), _target(remote_account_id)
    if not credential_id or not remote_account_id or not backend or not generation:
        return False
    sub2api.init()
    try:
        with conn.transaction(), conn.cursor(row_factory=dict_row) as cur:
            credential = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn, for_update=True)
            content = (credential or {}).get("content")
            if (not isinstance(content, dict) or sub2api.credential_generation(content) != generation
                    or not _queue_lock(cur, credential_id, backend)
                    or remote_account_id in deleted_targets(cur, credential_id, backend)):
                return False
            email = str(content.get("email") or "").strip()
            account = records.get_row_by(records.ACCOUNTS, "email", email, lower=True, conn=conn) if email else None
            # 手动上传只确认关联，启用调度仍应由原补传执行。
            existing = select(Job.id).where(equal(Job.backend, backend), equal(Job.credential_id, credential_id),
                or_(equal(Job.target_key, remote_account_id), equal(Job.remote_account_id, remote_account_id))).exists()
            scope = json_value(credential_scope(credential))
            execute(conn, insert(Job).from_select(
                ("filename", "backend", "target_key", "remote_account_id", "account_id", "credential_id", "email", "generation",
                 "credential_scope", "status", "stage", "trigger", "dispatch_requested"),
                select(literal(credential["filename"]), literal(backend), literal(remote_account_id), literal(remote_account_id),
                    literal(account["id"] if account else None), literal(credential_id), literal(email), literal(generation),
                    literal(scope, type_=Job.credential_scope.type), literal("linked"), literal("linked"), literal("manual_upload"), literal(False))
                    .where(~existing)).on_conflict_do_nothing())
            execute(conn, update(Job).where(equal(Job.backend, backend), equal(Job.credential_id, credential_id),
                or_(equal(Job.target_key, remote_account_id), equal(Job.remote_account_id, remote_account_id)),
                Job.status.not_in(("superseded", "disconnected"))).values(credential_scope=scope))
            changes = {"sub2api_account_id": remote_account_id, "sub2api_backend_identity": backend}
            if str(credential.get("sub2_sync_error") or "").startswith(f"{REMOTE_DELETED}:"):
                changes["sub2_sync_error"] = None
            records.patch_row(records.CODEX_CREDENTIALS, credential_id, changes, conn=conn)
            execute(conn, update(Deleted).where(equal(Deleted.credential_id, credential_id), equal(Deleted.backend, backend),
                Deleted.restored_at.is_(None)).values(restored_at=func.now()))
            return True
    except LockNotAvailable:
        return False
