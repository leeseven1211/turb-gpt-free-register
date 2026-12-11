"""密码恢复的执行归属、锁顺序和旧检查点接管。"""
from __future__ import annotations

from core.storage import postgres as pg, records
from core.storage.accounts.password_recoveries.storage import (
    PasswordRecoveryError,
    _Owner,
    _TABLE,
    _identity,
    _json_object,
)

_ACTIVE = {"running", "cancelling", "settling"}


def _fence(cur, owner: _Owner) -> tuple[dict, list[dict]]:
    """按 Run → 关联 Attempt → 账号锁定，与普通注册凭据写入保持同向。"""
    cur.execute(f"SELECT * FROM {pg.qualified('operation_runs')} WHERE id=%s FOR UPDATE", (owner.operation_run_id,))
    run = cur.fetchone()
    if not run or run["status"] not in _ACTIVE or run.get("cancel_requested_at"):
        raise PasswordRecoveryError("operation_inactive")
    if str(run.get("execution_id") or "") != owner.operation_execution_id:
        raise PasswordRecoveryError("operation_execution_mismatch")
    cur.execute(f"SELECT * FROM {pg.qualified('operation_tasks')} WHERE id=%s", (run["task_id"],))
    task = cur.fetchone() or {}
    if ((task.get("account_id") is not None and int(task["account_id"]) != owner.account_id)
            or (run.get("account_id") is not None and int(run["account_id"]) != owner.account_id)
            or (task.get("email_snapshot") and str(task["email_snapshot"]).strip().casefold() != owner.email)):
        raise PasswordRecoveryError("operation_identity_mismatch")
    # 提前锁定所有需要同步的原 Attempt；确认阶段复用此快照，持有账号锁后不再补锁。
    cur.execute(f"SELECT * FROM {pg.qualified('registration_attempts')} "
                "WHERE account_id=%s AND lower(COALESCE(NULLIF(email_snapshot,''),email))=%s ORDER BY id FOR UPDATE",
                (owner.account_id, owner.email))
    attempts = cur.fetchall()
    if owner.purpose == "registration":
        attempt = next((item for item in attempts if item["id"] == owner.attempt_id), {})
        if (not attempt or (attempt.get("active_execution_id")
                            and attempt["active_execution_id"] != owner.registration_execution_id)):
            raise PasswordRecoveryError("registration_identity_mismatch")
        # start_run/finish_run 均在事务内锁定或更新 Attempt；依靠已持有的 Attempt
        # 锁串行化归属变更，避免与 finish_run 的 Run → Attempt 顺序反向加锁。
        cur.execute(f"SELECT * FROM {pg.qualified('registration_runs')} WHERE id=%s", (owner.registration_run_id,))
        registration_run = cur.fetchone() or {}
        if (registration_run.get("attempt_id") != owner.attempt_id or registration_run.get("status") != "running"
                or registration_run.get("execution_id") != owner.registration_execution_id
                or registration_run.get("action_type") not in {"registration", "registration_resume"}):
            raise PasswordRecoveryError("registration_execution_mismatch")
        cur.execute(f"SELECT * FROM {pg.qualified('registration_jobs')} WHERE id=%s", (registration_run.get("job_id"),))
        job = cur.fetchone() or {}
        # Job 可不保存注册 worker 的执行标识；该标识由当前 RegistrationRun
        # 与已锁定 Attempt 共同确认，兼容操作 Run 则始终绑定 Job.job_uuid。
        if (job.get("attempt_id") != owner.attempt_id or job.get("status") != "running"
                or (job.get("execution_id") and job["execution_id"] != owner.registration_execution_id)
                or str(job.get("email") or "").strip().casefold() != owner.email
                or (job.get("account_id") is not None and job["account_id"] != owner.account_id)
                or run.get("source_system") != "registration_jobs" or run.get("source_id") != str(job.get("id"))
                or run.get("execution_id") != job.get("job_uuid")
                or task.get("attempt_id") != owner.attempt_id
                or task.get("task_type") not in {"registration", "registration_resume"}):
            raise PasswordRecoveryError("registration_operation_mapping_mismatch")
    else:
        task_type = task.get("task_type")
        task_data = {**_json_object(task.get("data")), **_json_object(run.get("data"))}
        setup_steps = task_data.get("steps")
        setup_has_password = setup_steps is None or (
            isinstance(setup_steps, (list, tuple)) and "password" in setup_steps
        )
        if (int(run.get("account_id") or 0) != owner.account_id
                or not (task_type in {"password_change", "password_reset_required", "password_setup"}
                        or task_type == "account_setup_retry" and setup_has_password)):
            raise PasswordRecoveryError("manual_operation_mismatch")
    account = records.get_row(records.ACCOUNTS, owner.account_id, conn=cur.connection, for_update=True)
    if not account or str(account.get("email") or "").strip().casefold() != owner.email:
        raise PasswordRecoveryError("account_identity_mismatch")
    if any(str(account.get(k) or "").casefold() == "deactivated" for k in ("account_status", "codex_status", "codex_credential_state")):
        raise PasswordRecoveryError("account_deactivated")
    if owner.purpose == "manual":
        cur.execute(f"SELECT 1 FROM {pg.qualified('account_operation_leases')} "
                    "WHERE account_id=%s AND run_id=%s AND lease_token=%s AND expires_at>now() FOR UPDATE",
                    (owner.account_id, owner.operation_run_id, str(owner.operation_lease_token or "")))
        if not cur.fetchone():
            raise PasswordRecoveryError("operation_lease_invalid")
    return account, attempts


def _operation_task_id(cur, operation_run_id: int) -> int:
    cur.execute(
        f"SELECT task_id FROM {pg.qualified('operation_runs')} WHERE id=%s",
        (int(operation_run_id),),
    )
    row = cur.fetchone() or {}
    task_id = row.get("task_id")
    if not isinstance(task_id, int) or task_id < 1:
        raise PasswordRecoveryError("operation_not_found")
    return task_id


def _manual_password_change_task_id(cur, owner: _Owner) -> int | None:
    if owner.purpose != "manual":
        return None
    return _manual_password_change_task_id_for_run(cur, owner.operation_run_id)


def _manual_password_change_task_id_for_run(cur, operation_run_id: int) -> int | None:
    cur.execute(
        f"SELECT run.task_id, task.task_type "
        f"FROM {pg.qualified('operation_runs')} run "
        f"JOIN {pg.qualified('operation_tasks')} task ON task.id=run.task_id "
        "WHERE run.id=%s",
        (int(operation_run_id),),
    )
    row = cur.fetchone() or {}
    return row.get("task_id") if row.get("task_type") in {"password_change", "password_reset_required"} else None


def _takeover(cur, row: dict, owner: _Owner) -> dict:
    if _identity(row, owner):
        return row
    cur.execute(f"SELECT status,execution_id FROM {pg.qualified('operation_runs')} WHERE id=%s", (row["operation_run_id"],))
    prior = cur.fetchone()
    if prior and prior["status"] in _ACTIVE and prior["execution_id"] == row["operation_execution_id"]:
        raise PasswordRecoveryError("owner_active")
    if row.get("registration_run_id"):
        cur.execute(f"SELECT status,execution_id FROM {pg.qualified('registration_runs')} WHERE id=%s", (row["registration_run_id"],))
        prior = cur.fetchone()
        if prior and prior["status"] == "running" and prior["execution_id"] == row["registration_execution_id"]:
            raise PasswordRecoveryError("owner_active")
    if owner.purpose == "registration" and row.get("attempt_id") not in {None, owner.attempt_id}:
        raise PasswordRecoveryError("registration_attempt_conflict")
    cur.execute(f"UPDATE {pg.qualified(_TABLE)} SET purpose=%s,operation_run_id=%s,operation_execution_id=%s,"
                "attempt_id=%s,registration_run_id=%s,registration_execution_id=%s,version=version+1,updated_at=now() WHERE id=%s RETURNING *",
                (owner.purpose, owner.operation_run_id, owner.operation_execution_id, owner.attempt_id,
                 owner.registration_run_id, owner.registration_execution_id, row["id"]))
    return cur.fetchone()
