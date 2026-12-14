"""Sub2API 远端确认和失效目标替代时的任务账本写入。"""

from __future__ import annotations

from sqlalchemy import any_, case, func, insert, or_, select, update
from core.storage.orm.domain_commands import all_rows, columns, equal, json_value, one
from core.storage.orm.integration_entities import Sub2apiJob as Job


from core.storage.sub2api_job_model import ACTIVE, _table
from core.storage.sub2api_repair_ownership import credential_scope as binding_scope


def _confirm_success_job(cur, *, credential, account, backend, generation, remote_account_id, count_upload):
    scope = json_value(binding_scope(credential))
    rows = all_rows(cur.connection, select(*columns(Job)).where(Job.credential_id == int(credential["id"]),
        equal(Job.backend, backend), or_(equal(Job.target_key, remote_account_id), equal(Job.remote_account_id, remote_account_id)))
        .order_by(Job.id).with_for_update(nowait=True))
    if rows:
        if any(row["status"] in {"cancelled", "superseded", "disconnected"} for row in rows):
            return None, False
        counted = any(
            row["generation"] == generation and row["trigger"] == "confirmation_counted" for row in rows
        )
        count_now = bool(count_upload and not counted)
        row = one(cur.connection, update(Job).where(Job.id == any_([row["id"] for row in rows])).values(
            filename=credential["filename"], remote_account_id=int(remote_account_id), account_id=int(account["id"]) if account else None,
            email=account["email"] if account else credential["content"]["email"], generation=generation, credential_scope=scope,
            status="success", stage="complete", error_code=None, error=None,
            trigger="confirmation_counted" if counted or count_upload else "confirmation", task_id=None, run_id=None,
            dispatch_requested=False, next_attempt_at=func.now(), updated_at=func.now()).returning(*columns(Job)))
        return row, count_now
    row = one(cur.connection, insert(Job).values(filename=credential["filename"], backend=backend,
        target_key=int(remote_account_id), remote_account_id=int(remote_account_id), account_id=int(account["id"]) if account else None,
        credential_id=int(credential["id"]), email=account["email"] if account else credential["content"]["email"],
        generation=generation, credential_scope=scope, status="success", stage="complete",
        trigger="confirmation_counted" if count_upload else "confirmation", dispatch_requested=False, next_attempt_at=func.now())
        .returning(*columns(Job)))
    return row, bool(count_upload)


def _prepare_unconfirmed_replacement_job(
    cur, *, credential, account, backend, generation, remote_account_id
):
    rows = all_rows(cur.connection, select(*columns(Job)).where(Job.credential_id == int(credential["id"]),
        equal(Job.backend, backend), or_(equal(Job.target_key, remote_account_id), equal(Job.remote_account_id, remote_account_id)))
        .order_by(Job.id).with_for_update(nowait=True))
    if any(row["status"] in {"cancelled", "superseded", "disconnected"} for row in rows):
        return None
    current_rows = [row for row in rows if row["generation"] == generation]
    current = next((row for row in current_rows if row["status"] == "success"), None)
    if current:
        confirmed, _ = _confirm_success_job(
            cur, credential=credential, account=account, backend=backend,
            generation=generation, remote_account_id=remote_account_id, count_upload=False,
        )
        return confirmed
    current = next((row for row in current_rows if row["status"] in ACTIVE), None)
    if current:
        return current
    current = next((row for row in current_rows if row["status"] == "pending"), None)

    account_id = int(account["id"]) if account else None
    email = account["email"] if account else credential["content"]["email"]
    if rows:
        row = current or rows[0]
        return one(cur.connection, update(Job).where(Job.id == row["id"]).values(filename=credential["filename"],
            remote_account_id=int(remote_account_id), account_id=account_id, email=email, generation=generation,
            status="pending", stage="pending", error_code=None, error=None, trigger="replacement", task_id=None, run_id=None,
            dispatch_requested=True, attempt_count=case((Job.generation != generation, 0), else_=Job.attempt_count),
            next_attempt_at=func.now(), updated_at=func.now()).returning(*columns(Job)))
    return one(cur.connection, insert(Job).values(filename=credential["filename"], backend=backend,
        target_key=int(remote_account_id), remote_account_id=int(remote_account_id), account_id=account_id,
        credential_id=int(credential["id"]), email=email, generation=generation, status="pending", stage="pending",
        trigger="replacement", dispatch_requested=True, next_attempt_at=func.now()).returning(*columns(Job)))
