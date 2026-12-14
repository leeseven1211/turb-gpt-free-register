"""未运行补传时，迁移已确认存在的同身份 Sub2API 目标。"""

from __future__ import annotations

import json
import time

from sqlalchemy import any_, bindparam, case, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm.domain_commands import all_rows, columns, equal, execute, one
from core.storage.orm.integration_entities import Sub2apiJob as Job
from core.storage.orm.domain_entities import Sub2apiRepair as Repair

from psycopg.errors import LockNotAvailable
from psycopg.rows import dict_row

from core.storage import postgres, records, sub2api
from core.storage import sub2api_associations as associations
from core.storage.operations import store as operation
from core.storage.sub2api_repair_ownership import credential_scope, job_binding_matches


_CANCEL_CODES = {"sub2api_sync_cancelled", "repair_cancelled"}
_CANCEL_STATUSES = ("cancelled", "canceled", "cancelling", "stopping", "stopped", "terminated")
_REUSABLE_STATUSES = {"success", "linked", "cancelled"}


def _lock_record(cur, table, row_id):
    cur.execute(f"SELECT * FROM {postgres.qualified(table.name)} WHERE id=%s FOR UPDATE NOWAIT", (row_id,))
    return records.merge_row(table, cur.fetchone())


def _account_busy(cur, account_id):
    cur.execute(f"""SELECT EXISTS (
        SELECT 1 FROM {operation._table('operation_runs')}
        WHERE account_id=%s AND resource_family='openai_interactive' AND status=ANY(%s)
    ) OR EXISTS (
        SELECT 1 FROM {operation._table('account_operation_leases')}
        WHERE account_id=%s AND resource_family='openai_interactive' AND expires_at>now()
    ) AS busy""", (account_id, list(sub2api.ACTIVE), account_id))
    return cur.fetchone()["busy"]


def _cancellation(cur, account_id, repair, old_jobs):
    last_code = str(repair.get("last_code") or "")
    if last_code in _CANCEL_CODES:
        return last_code
    if any(row["status"] == "cancelled" for row in old_jobs):
        return "sub2api_sync_cancelled"
    run_ids = [row["run_id"] for row in old_jobs if row["run_id"]]
    repair_run = associations._target(repair.get("run_id"))
    if repair_run:
        run_ids.append(repair_run)
    if not account_id or not run_ids:
        return ""
    cur.execute(f"""SELECT status,cancel_requested_at,result_summary->'sub2api_sync'->>'status' AS sync_status
        FROM {operation._table('operation_runs')} WHERE id=ANY(%s) AND account_id=%s
        ORDER BY id FOR UPDATE NOWAIT""", (run_ids, account_id))
    runs = list(cur.fetchall())
    if any(row["sync_status"] == "cancelled" for row in runs):
        return "sub2api_sync_cancelled"
    return "repair_cancelled" if any(
        row["cancel_requested_at"] or row["status"] in _CANCEL_STATUSES for row in runs
    ) else ""


def _migrate_primary(conn, cur, *, credential, account, backend, old_id, new_id, owned):
    primary = associations._target(credential.get("sub2api_account_id"))
    primary_backend = credential.get("sub2api_backend_identity")
    primary_matches = primary == old_id and primary_backend == backend
    extra_value = (account or {}).get("extra_json")
    extra = associations._object(extra_value)
    extra_backend = extra.get("sub2api_backend_identity")
    old_extra = associations._target(extra.get("sub2api_account_id")) == old_id
    legacy_primary = primary == old_id and not primary_backend and owned
    legacy_extra = old_extra and not extra_backend and owned and not (primary == old_id and primary_backend)
    if legacy_primary or legacy_extra:
        account_id = account["id"] if account else None
        if not associations.legacy_target_owned(cur, credential["id"], account_id, backend, old_id):
            legacy_primary = legacy_extra = False
    changes = {"sub2api_account_id": new_id, "sub2api_backend_identity": backend}
    if primary_matches or legacy_primary:
        records.patch_row(records.CODEX_CREDENTIALS, credential["id"], changes, conn=conn)
    if old_extra and (extra_backend == backend or (not extra_backend and primary_matches) or legacy_extra):
        extra.update(changes)
        records.patch_row(records.ACCOUNTS, account["id"], {
            "extra_json": json.dumps(extra, ensure_ascii=False) if isinstance(extra_value, str) else extra,
        }, conn=conn)


def reconcile_inactive_target(
    credential_id: int, backend: str, old_id: int, new_id: int, *, generation: str, credentials_confirmed: bool,
) -> bool:
    """记录调用方已核验的替代目标，遇到状态变化时保留原关联供下轮复核。"""
    credential_id, old_id, new_id = map(associations._target, (credential_id, old_id, new_id))
    if (not all((credential_id, old_id, new_id)) or old_id == new_id
            or not isinstance(backend, str) or not backend.strip() or not generation
            or not isinstance(credentials_confirmed, bool)):
        return False
    sub2api.init()
    operation.init()
    try:
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            return _reconcile(conn, cur, credential_id, backend, old_id, new_id, generation, credentials_confirmed)
    except LockNotAvailable:
        return False


def _reconcile(conn, cur, credential_id, backend, old_id, new_id, generation, credentials_confirmed):
    snapshot = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn)
    email = str((snapshot or {}).get("email") or "").strip().lower()
    if not email:
        return False
    account = records.get_row_by(records.ACCOUNTS, "email", email, lower=True, conn=conn)
    account_id = account["id"] if account else None
    if account_id:
        cur.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0)) AS acquired",
                    (sub2api._repair_lock_key(backend, account_id),))
        if not cur.fetchone()["acquired"]:
            return False
        account = _lock_record(cur, records.ACCOUNTS, account_id)
        if str((account or {}).get("email") or "").strip().lower() != email or _account_busy(cur, account_id):
            return False

    credential = _lock_record(cur, records.CODEX_CREDENTIALS, credential_id)
    content = (credential or {}).get("content")
    if (not isinstance(content, dict) or credential.get("archived")
            or str(credential.get("email") or "").strip().lower() != email
            or str(content.get("email") or "").strip().lower() != email
            or not str(content.get("account_id") or content.get("chatgpt_account_id") or "").strip()
            or not all(str(content.get(field) or "").strip() for field in ("access_token", "refresh_token"))
            or sub2api.credential_generation(content) != generation
            or not associations._queue_lock(cur, credential_id, backend)):
        return False
    deleted = associations.deleted_targets(cur, credential_id, backend)
    if old_id in deleted or new_id in deleted:
        return False

    jobs = all_rows(conn, select(*columns(Job)).where(equal(Job.backend, backend), or_(equal(Job.credential_id, credential_id),
        Job.credential_id.is_(None) & equal(Job.filename, credential["filename"]) & (func.lower(func.btrim(Job.email)) == email)))
        .order_by(Job.id).with_for_update(nowait=True))
    old_jobs = [row for row in jobs if old_id in (row["target_key"], row["remote_account_id"])
                and row["status"] != "superseded" and job_binding_matches(row, credential)]
    if any(row["status"] in (*sub2api.ACTIVE, "disconnected") or associations.job_target(row) != old_id
           for row in old_jobs):
        return False
    new_jobs = [row for row in jobs if new_id in (row["target_key"], row["remote_account_id"])]
    if any(row["status"] in {"superseded", "disconnected"}
           or (row["generation"] != generation and row["status"] not in _REUSABLE_STATUSES)
           or associations.job_target(row) != new_id or row["credential_id"] != credential_id for row in new_jobs):
        return False

    repair_table = postgres.qualified("sub2api_monitor_repairs")
    repair = {}
    if account_id:
        state = one(conn, select(Repair.data).where(equal(Repair.backend, backend), equal(Repair.account_id, account_id)).with_for_update(nowait=True))
        repair = dict((state or {}).get("data") or {})
    targets, replaced = sub2api._repair_targets(repair)
    if (str(old_id) in replaced or str(new_id) in replaced or repair.get("manual_requested")
            or new_id in (repair.get("disconnected_targets") or [])):
        return False
    owned = any(row["status"] in {"success", "linked", "cancelled"} for row in old_jobs)
    if old_id in targets and not owned:
        owned = (credential_id, old_id) in associations.association_refs(cur, backend, credential_id=credential_id)
    if not owned:
        return False

    cancel_code = _cancellation(cur, account_id, repair, old_jobs)
    if any(row["status"] == "cancelled" for row in new_jobs):
        cancel_code = cancel_code or "sub2api_sync_cancelled"
    if cancel_code and any(row["status"] not in _REUSABLE_STATUSES for row in new_jobs):
        return False
    status = "cancelled" if cancel_code else "success" if credentials_confirmed else "pending"
    scope = credential_scope(credential) if status in {"success", "pending"} else None
    scope_json = json.dumps(scope) if scope else None
    if new_jobs:
        # 已独立排队或确认的目标保留原有任务、重试和回执。
        if cancel_code or all(row["status"] == "linked" or (
            row["status"] == "success" and row["generation"] != generation
        ) for row in new_jobs):
            reusable = new_jobs
            if status == "pending":
                reusable = [next((row for row in new_jobs if row["target_key"] == new_id), new_jobs[0])]
            execute(conn, update(Job).where(Job.id == any_([row["id"] for row in reusable])).values(
                generation=generation, credential_scope=func.coalesce(bindparam("scope", scope, type_=Job.credential_scope.type), Job.credential_scope),
                status=status, stage="complete" if status == "success" else status, error_code=cancel_code or None, error=None,
                trigger="replacement", dispatch_requested=status == "pending", task_id=case((status == "pending", None), else_=Job.task_id),
                run_id=case((status == "pending", None), else_=Job.run_id),
                attempt_count=case((Job.generation != generation, 0), else_=Job.attempt_count), next_attempt_at=func.now(), updated_at=func.now()))
        else:
            status = "success" if all(row["status"] == "success" and row["generation"] == generation
                                      for row in new_jobs) else "pending"
    else:
        inserted = one(conn, insert(Job).values(filename=credential["filename"], backend=backend, target_key=new_id,
            remote_account_id=new_id, account_id=account_id, credential_id=credential_id, email=email, generation=generation,
            credential_scope=scope, status=status, stage="complete" if status == "success" else status,
            trigger="replacement", dispatch_requested=status == "pending", error_code=cancel_code or None).on_conflict_do_nothing().returning(Job.id))
        if inserted is None:
            return False
    if old_jobs:
        execute(conn, update(Job).where(Job.id == any_([row["id"] for row in old_jobs])).values(status="superseded", stage="superseded",
            dispatch_requested=False, updated_at=func.now()))
    if cancel_code:
        # 旧泛补传没有目标 ID，可能绕过替代目标的取消状态。
        untargeted = [row["id"] for row in jobs if row["target_key"] == 0 and row["remote_account_id"] is None
                      and row["status"] in (*sub2api.ACTIVE, "pending", "blocked_backend")]
        if untargeted:
            execute(conn, update(Job).where(Job.id == any_(untargeted)).values(status="cancelled", stage="cancelled", trigger="replacement",
                dispatch_requested=False, error_code=cancel_code, error="用户已停止补传，可手动再次排队", updated_at=func.now()))
    _migrate_primary(conn, cur, credential=credential, account=account, backend=backend,
                     old_id=old_id, new_id=new_id, owned=owned)
    if not account_id:
        return True

    repair["remote_account_ids"] = targets if old_id in targets else [*targets, old_id]
    targets, replaced = sub2api._repair_targets(repair, {str(old_id): new_id})
    repair.update(remote_account_ids=targets, superseded_targets=replaced, source_generation=generation)
    completed = {associations.job_target(row) for row in jobs
                 if row["status"] == "success" and row["generation"] == generation}
    if status == "success":
        completed.add(new_id)
    if cancel_code:
        repair.update(stage="waiting_manual", last_code=cancel_code, manual_requested=False)
    elif set(targets) <= completed:
        repair.update(stage="idle", last_code="sync_complete", last_sync_generation=generation,
                      last_sync_at=time.time(), manual_requested=False)
    else:
        repair.update(stage="sync_wait", last_code="sync_pending")
    statement = insert(Repair).values(backend=backend, account_id=account_id, data=json.loads(json.dumps(repair, ensure_ascii=False)))
    execute(conn, statement.on_conflict_do_update(index_elements=[Repair.backend, Repair.account_id],
        set_={"data": statement.excluded.data, "updated_at": func.now()}))
    return True
