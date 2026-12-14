"""密码恢复的执行归属、锁顺序和旧检查点接管。"""
from __future__ import annotations
from sqlalchemy import func, select, update
from core.storage.accounts.entities import AccountPasswordRecovery
from core.storage.orm.domain_entities import entity_dict
from core.storage.orm.operation_entities import OperationRun, OperationTask
from core.storage.orm.operation_runtime_entities import AccountOperationLease
from core.storage.orm.registration_entities import RegistrationFact, RegistrationRun
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session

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
    with orm_session(cur.connection) as session:
        entity = session.scalar(select(OperationRun).where(OperationRun.id == owner.operation_run_id).with_for_update())
        run = entity_dict(entity) if entity is not None else None
    if not run or run["status"] not in _ACTIVE or run.get("cancel_requested_at"):
        raise PasswordRecoveryError("operation_inactive")
    if str(run.get("execution_id") or "") != owner.operation_execution_id:
        raise PasswordRecoveryError("operation_execution_mismatch")
    with orm_session(cur.connection) as session:
        entity = session.scalar(select(OperationTask).where(OperationTask.id == run['task_id']))
        task = entity_dict(entity) if entity is not None else {}
    if ((task.get("account_id") is not None and int(task["account_id"]) != owner.account_id)
            or (run.get("account_id") is not None and int(run["account_id"]) != owner.account_id)
            or (task.get("email_snapshot") and str(task["email_snapshot"]).strip().casefold() != owner.email)):
        raise PasswordRecoveryError("operation_identity_mismatch")
    # 提前锁定所有需要同步的原 Attempt；确认阶段复用此快照，持有账号锁后不再补锁。
    model = RegistrationFact
    statement = select(model).where(model.account_id == owner.account_id,
        func.lower(func.coalesce(func.nullif(model.email_snapshot, ''), model.email)) == owner.email).order_by(model.id).with_for_update()
    with orm_session(cur.connection) as session:
        attempts = [entity_dict(row) for row in session.scalars(statement)]
    if owner.purpose == "registration":
        attempt = next((item for item in attempts if item["id"] == owner.attempt_id), {})
        if (not attempt or (attempt.get("active_execution_id")
                            and attempt["active_execution_id"] != owner.registration_execution_id)):
            raise PasswordRecoveryError("registration_identity_mismatch")
        # start_run/finish_run 均在事务内锁定或更新 Attempt；依靠已持有的 Attempt
        # 锁串行化归属变更，避免与 finish_run 的 Run → Attempt 顺序反向加锁。
        with orm_session(cur.connection) as session:
            entity = session.scalar(select(RegistrationRun).where(RegistrationRun.id == owner.registration_run_id))
            registration_run = entity_dict(entity) if entity is not None else {}
        if (registration_run.get("attempt_id") != owner.attempt_id or registration_run.get("status") != "running"
                or registration_run.get("execution_id") != owner.registration_execution_id
                or registration_run.get("action_type") not in {"registration", "registration_resume"}):
            raise PasswordRecoveryError("registration_execution_mismatch")
        model = record_model(records.JOBS)
        with orm_session(cur.connection) as session:
            entity = session.scalar(select(model).where(model.id == registration_run.get('job_id')))
            job = entity_row(records.JOBS, entity) if entity is not None else {}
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
        model = AccountOperationLease
        statement = select(model.account_id).where(model.account_id == owner.account_id, model.run_id == owner.operation_run_id,
            model.lease_token == str(owner.operation_lease_token or ''), model.expires_at > func.now()).with_for_update()
        with orm_session(cur.connection) as session:
            leased_account = session.scalar(statement)
        if leased_account is None:
            raise PasswordRecoveryError("operation_lease_invalid")
    return account, attempts


def _operation_task_id(cur, operation_run_id: int) -> int:
    with orm_session(cur.connection) as session:
        task_id = session.scalar(select(OperationRun.task_id).where(OperationRun.id == int(operation_run_id)))
    if not isinstance(task_id, int) or task_id < 1:
        raise PasswordRecoveryError("operation_not_found")
    return task_id


def _manual_password_change_task_id(cur, owner: _Owner) -> int | None:
    if owner.purpose != "manual":
        return None
    return _manual_password_change_task_id_for_run(cur, owner.operation_run_id)


def _manual_password_change_task_id_for_run(cur, operation_run_id: int) -> int | None:
    statement = select(OperationRun.task_id, OperationTask.task_type).join(OperationTask,
        OperationTask.id == OperationRun.task_id).where(OperationRun.id == int(operation_run_id))
    with orm_session(cur.connection) as session:
        row = session.execute(statement).mappings().first() or {}
    return row.get("task_id") if row.get("task_type") in {"password_change", "password_reset_required"} else None


def _takeover(cur, row: dict, owner: _Owner) -> dict:
    if _identity(row, owner):
        return row
    with orm_session(cur.connection) as session:
        prior = session.execute(select(OperationRun.status, OperationRun.execution_id).where(
            OperationRun.id == row['operation_run_id'])).mappings().first()
    if prior and prior["status"] in _ACTIVE and prior["execution_id"] == row["operation_execution_id"]:
        raise PasswordRecoveryError("owner_active")
    if row.get("registration_run_id"):
        with orm_session(cur.connection) as session:
            prior = session.execute(select(RegistrationRun.status, RegistrationRun.execution_id).where(
                RegistrationRun.id == row['registration_run_id'])).mappings().first()
        if prior and prior["status"] == "running" and prior["execution_id"] == row["registration_execution_id"]:
            raise PasswordRecoveryError("owner_active")
    if owner.purpose == "registration" and row.get("attempt_id") not in {None, owner.attempt_id}:
        raise PasswordRecoveryError("registration_attempt_conflict")
    model = AccountPasswordRecovery
    statement = update(model).where(model.id == row['id']).values(purpose=owner.purpose, operation_run_id=owner.operation_run_id,
        operation_execution_id=owner.operation_execution_id, attempt_id=owner.attempt_id, registration_run_id=owner.registration_run_id,
        registration_execution_id=owner.registration_execution_id, version=model.version + 1, updated_at=func.now()).returning(model).execution_options(
            synchronize_session=False)
    with orm_session(cur.connection) as session:
        return entity_dict(session.scalar(statement))
