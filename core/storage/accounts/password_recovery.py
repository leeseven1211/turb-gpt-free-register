"""密码恢复仓储入口与确认事务。

未完成候选独立于诊断及任务历史。旧密码保存在私有密文历史中。
"""
from __future__ import annotations
from sqlalchemy import case, func, update
from core.storage.accounts.entities import AccountPasswordRecovery
from core.storage.orm.domain_entities import entity_dict
from core.storage.orm.session import orm_session

import json
from dataclasses import replace

from psycopg.rows import dict_row

from core.storage import postgres as pg
from core.storage.accounts.password_recoveries.checkpoints import (
    _checkpoint,
    _confirm,
    get_password_recovery,
    prepare_password_recovery,
    resume_password_recovery,
)
from core.storage.accounts.password_recoveries.manual import (
    has_manual_password_change_checkpoint,
    resume_manual_password_change,
)
from core.storage.accounts.password_recoveries.ownership import _fence, _operation_task_id
from core.storage.accounts.password_recoveries.provenance import (
    _normalize_device_replay_provenance,
    _same_device_replay_provenance,
    _validate_protocol_session as _validate_protocol_session,
    validate_device_replay_provenance,
)
from core.storage.accounts.password_recoveries.sessions import (
    complete_manual_password_change,
    save_manual_password_change_session,
    save_password_recovery_session,
)
from core.storage.accounts.password_recoveries.storage import (
    PasswordRecoveryError,
    PrivateCheckpoint,
    _Owner as _Owner,
    _TABLE,
    _cipher,
    _completion_task_ids,
    _credentials,
    _database_errors,
    _owned_checkpoint,
    _owner,
    _restore_recovery_intent,
    _validate_password,
    init,
)

_CONFIRMATIONS = {"password_change_response", "password_add_response", "candidate_login"}


def transition_password_recovery(recovery_id: int, *, expected_version: int, state: str,
                                 confirmation: str | None = None,
                                 completion_pending: bool | None = None,
                                 device_replay_provenance: dict | None = None,
                                 candidate_login_submission_id: str | None = None,
                                 candidate_login_original_submission_id: str | None = None,
                                 candidate_login_job_id: int | None = None, **owner) -> PrivateCheckpoint:
    """推进检查点；明确确认时，同一事务更新账号与关联 Attempt 当前密码。"""
    identity = _owner(owner)
    expected_provenance = _normalize_device_replay_provenance(
        device_replay_provenance, required=device_replay_provenance is not None
    )
    if state not in {"prepared", "started", "unknown", "confirmed"}:
        raise PasswordRecoveryError("state_invalid")
    if (state == "confirmed" and confirmation not in _CONFIRMATIONS) or (state != "confirmed" and confirmation is not None):
        raise PasswordRecoveryError("confirmation_invalid")
    if completion_pending is not None and (state != "confirmed" or type(completion_pending) is not bool):
        raise PasswordRecoveryError("completion_pending_invalid")
    candidate_login = candidate_login_submission_id is not None
    if (candidate_login and (identity.purpose != "registration" or state != "confirmed" or confirmation != "candidate_login"
                            or not candidate_login_submission_id or type(candidate_login_job_id) is not int)):
        raise PasswordRecoveryError("candidate_login_context_invalid")
    if not candidate_login and (candidate_login_original_submission_id is not None or candidate_login_job_id is not None):
        raise PasswordRecoveryError("candidate_login_context_invalid")
    cipher, key = _cipher()
    init()
    with _database_errors(), pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        account, attempts = _fence(cur, identity)
        row = _owned_checkpoint(cur, recovery_id, identity)
        payload = _credentials(row, cipher)
        stored_provenance = _normalize_device_replay_provenance(
            payload.get("device_replay_provenance"), required=False
        )
        if expected_provenance is not None:
            if stored_provenance is None:
                raise PasswordRecoveryError("recovery_source_binding_missing")
            if not _same_device_replay_provenance(stored_provenance, expected_provenance):
                raise PasswordRecoveryError("recovery_source_binding_conflict")
        row, payload = _restore_recovery_intent(cur, row, payload, cipher)
        if confirmation == "password_add_response" and (
                identity.purpose != "manual" or payload.get("intent") != "password_add"):
            raise PasswordRecoveryError("password_add_context_invalid")
        if confirmation in {"password_change_response", "candidate_login"} and (
                payload.get("intent", "password_change") != "password_change"):
            raise PasswordRecoveryError("recovery_intent_conflict")
        if completion_pending and (
                confirmation != "password_change_response"
                or identity.purpose != "manual"
                or payload.get("intent", "password_change") != "password_change"):
            raise PasswordRecoveryError("completion_pending_invalid")
        original_fact = None
        if candidate_login:
            from core.storage import registration

            if row["version"] != expected_version:
                raise PasswordRecoveryError("version_conflict")
            if row["state"] not in {"started", "unknown", "confirmed"}:
                raise PasswordRecoveryError("state_transition_invalid")
            # 专用候选路径必须从原正式密码收口；已确认重入只允许已提交的候选。
            _validate_password(identity, account, attempts, payload, key, confirmed=row["state"] == "confirmed")
            attempt = next(item for item in attempts if item["id"] == identity.attempt_id)
            try:
                fact = registration._complete_saved_password_login_submission(
                    cur, attempt=attempt, submission_id=candidate_login_original_submission_id,
                    replacement_submission_id=candidate_login_submission_id, email=identity.email,
                    password=payload["password"] if row["state"] == "confirmed" else payload["old_password"],
                    run_id=identity.registration_run_id, execution_id=identity.registration_execution_id,
                    job_id=candidate_login_job_id, require_network=True,
                )
            except (ValueError, LookupError):
                raise PasswordRecoveryError("candidate_login_fact_invalid") from None
            if candidate_login_original_submission_id:
                original_fact = fact
        if row["state"] == state == "confirmed":
            if completion_pending is not None and row["version"] != expected_version:
                raise PasswordRecoveryError("version_conflict")
            _confirm(cur, row, identity, account, attempts, payload, key)
            return replace(_checkpoint(row, cipher), candidate_login_original_fact=original_fact)
        if row["version"] != expected_version:
            raise PasswordRecoveryError("version_conflict")
        if row["state"] == state:
            return _checkpoint(row, cipher)
        if state not in {"prepared": {"started"}, "started": {"unknown", "confirmed"}, "unknown": {"confirmed"}, "confirmed": set()}[row["state"]]:
            raise PasswordRecoveryError("state_transition_invalid")
        if state == "confirmed":
            _confirm(cur, row, identity, account, attempts, payload, key)
            if completion_pending is not None:
                payload["completion_pending"] = completion_pending
                task_ids = _completion_task_ids(payload)
                task_id = _operation_task_id(cur, identity.operation_run_id)
                if task_id not in task_ids:
                    task_ids.append(task_id)
                payload["completion_task_ids"] = task_ids
        elif state == "started":
            _validate_password(identity, account, attempts, payload, key)
        encrypted = cipher.encrypt(json.dumps(payload, ensure_ascii=False).encode()).decode("ascii")
        model = AccountPasswordRecovery
        statement = update(model).where(model.id == int(recovery_id)).values(state=state, version=model.version + 1,
            confirmation=confirmation, updated_at=func.now(), credential_ciphertext=encrypted,
            confirmed_at=case((state == 'confirmed', func.now()), else_=model.confirmed_at)).returning(model).execution_options(
                synchronize_session=False)
        with orm_session(conn) as session:
            return replace(_checkpoint(entity_dict(session.scalar(statement)), cipher), candidate_login_original_fact=original_fact)


__all__ = ["PrivateCheckpoint", "PasswordRecoveryError", "prepare_password_recovery", "resume_password_recovery",
           "resume_manual_password_change", "get_password_recovery", "transition_password_recovery",
           "save_password_recovery_session", "save_manual_password_change_session",
           "complete_manual_password_change", "has_manual_password_change_checkpoint",
           "validate_device_replay_provenance"]
