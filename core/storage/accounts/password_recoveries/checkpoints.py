"""待确认密码检查点的准备、读取和原子密码投影。"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Callable

from cryptography.fernet import Fernet
from psycopg.rows import dict_row
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.accounts.entities import AccountPasswordRecovery
from core.storage.orm.domain_entities import entity_dict
from core.storage.orm.session import orm_session
from core.storage.orm.registration_entities import RegistrationFact

from core.storage import postgres as pg, records
from core.storage.accounts.password_recoveries.ownership import (
    _fence,
    _manual_password_change_task_id,
    _manual_password_change_task_id_for_run,
    _takeover,
)
from core.storage.accounts.password_recoveries.provenance import (
    _normalize_device_replay_provenance,
    _same_device_replay_provenance,
)
from core.storage.accounts.password_recoveries.storage import (
    PasswordRecoveryError,
    PrivateCheckpoint,
    _Owner,
    _TABLE,
    _cipher,
    _completion_task_ids,
    _credentials,
    _database_errors,
    _json_object,
    _owned_checkpoint,
    _owner,
    _password,
    _password_version,
    _restore_recovery_intent,
    _validate_attempt_passwords,
    _validate_password,
    init,
)


def _checkpoint(row: dict, cipher: Fernet) -> PrivateCheckpoint:
    payload = _credentials(row, cipher)
    try:
        provenance = _normalize_device_replay_provenance(
            payload.get("device_replay_provenance"), required=False
        )
    except PasswordRecoveryError:
        raise PasswordRecoveryError("credential_decryption_failed") from None
    return PrivateCheckpoint(recovery_id=int(row["id"]), **{key: row[key] for key in (
        "state", "version", "account_id", "email", "purpose", "operation_run_id", "operation_execution_id",
        "attempt_id", "registration_run_id", "registration_execution_id")},
        **{key: payload[key] for key in ("account_password_version", "old_password", "password")},
        intent=payload.get("intent", "password_change"),
        completion_pending=payload.get("completion_pending", False),
        device_replay_provenance=provenance)


def _prepare_or_resume(owner_values: dict, candidate_factory: Callable[[], str] | None,
                       intent: str | None = None,
                       device_replay_provenance: dict | None = None,
                       *, allow_prepared_password_add: bool = False) -> PrivateCheckpoint | None:
    owner = _owner(owner_values)
    expected_provenance = _normalize_device_replay_provenance(
        device_replay_provenance, required=device_replay_provenance is not None
    )
    if intent not in {None, "password_change", "password_add"} or (
            intent == "password_add" and owner.purpose != "manual"):
        raise PasswordRecoveryError("recovery_intent_invalid")
    cipher, key = _cipher()
    init()
    with _database_errors(), pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        account, attempts = _fence(cur, owner)
        model = AccountPasswordRecovery
        statement = select(model).where(model.account_id == owner.account_id, model.email == owner.email,
            model.state != 'confirmed').with_for_update()
        with orm_session(conn) as session:
            pending_entity = session.scalar(statement)
            pending = entity_dict(pending_entity) if pending_entity is not None else None
        if pending:
            payload = _credentials(pending, cipher)
            pending, payload = _restore_recovery_intent(cur, pending, payload, cipher)
            change_intent = False
            if intent is not None and payload.get("intent", "password_change") != intent:
                change_intent = (
                    allow_prepared_password_add and candidate_factory is None
                    and intent == "password_change" and payload.get("intent") == "password_add"
                    and owner.purpose == pending["purpose"] == "manual" and pending["state"] == "prepared"
                    and _manual_password_change_task_id(cur, owner) is not None
                )
                if not change_intent:
                    raise PasswordRecoveryError("recovery_intent_conflict")
            stored_provenance = _normalize_device_replay_provenance(
                payload.get("device_replay_provenance"), required=False
            )
            if expected_provenance is not None:
                if stored_provenance is None:
                    raise PasswordRecoveryError("recovery_source_binding_missing")
                if not _same_device_replay_provenance(stored_provenance, expected_provenance):
                    raise PasswordRecoveryError("recovery_source_binding_conflict")
            _validate_password(owner, account, attempts, payload, key,
                               allow_candidate=pending["state"] in {"started", "unknown"})
            taken = _takeover(cur, pending, owner)
            changed = change_intent
            if change_intent:
                # 只有未派发补密码候选可以衔接独立改密，原候选和归属历史留在密文中。
                payload["intent_history"] = [*payload.get("intent_history", []), {
                    "intent": "password_add", "state": pending["state"],
                    "operation_run_id": pending["operation_run_id"],
                }]
                payload["intent"] = "password_change"
            task_id = _manual_password_change_task_id(cur, owner)
            if task_id is not None:
                task_ids = _completion_task_ids(payload)
                origin_task_id = _manual_password_change_task_id_for_run(
                    cur, pending["operation_run_id"]
                )
                if origin_task_id is not None and origin_task_id not in task_ids:
                    task_ids.append(origin_task_id)
                    changed = True
                if task_id not in task_ids:
                    task_ids.append(task_id)
                    changed = True
                payload["completion_task_ids"] = task_ids
            if changed:
                encrypted = cipher.encrypt(json.dumps(payload, ensure_ascii=False).encode()).decode("ascii")
                statement = update(model).where(model.id == int(taken['id'])).values(credential_ciphertext=encrypted,
                    updated_at=func.now()).returning(model).execution_options(synchronize_session=False)
                with orm_session(conn) as session:
                    taken = entity_dict(session.scalar(statement))
            return _checkpoint(taken, cipher)
        if candidate_factory is None:
            return None
        old_password = _password(account)
        _validate_attempt_passwords(attempts, {old_password})
        if owner.purpose == "registration" and not old_password:
            raise PasswordRecoveryError("password_conflict")
        try:
            candidate = candidate_factory()
        except Exception:
            raise PasswordRecoveryError("candidate_generation_failed") from None
        if not isinstance(candidate, str) or not candidate.strip() or candidate != candidate.strip() or candidate == old_password:
            raise PasswordRecoveryError("candidate_invalid")
        payload = {"purpose": "turb_password_recovery", "format_version": 1, "account_id": owner.account_id,
                   "email": owner.email, "old_password": old_password, "password": candidate,
                   "intent": intent or "password_change",
                   "account_password_version": _password_version(owner, old_password, key)}
        if expected_provenance is not None:
            payload["device_replay_provenance"] = expected_provenance
        task_id = _manual_password_change_task_id(cur, owner)
        if task_id is not None:
            payload["completion_task_ids"] = [task_id]
        encrypted = cipher.encrypt(json.dumps(payload, ensure_ascii=False).encode()).decode("ascii")
        statement = insert(model).values(account_id=owner.account_id, email=owner.email, purpose=owner.purpose,
            state='prepared', operation_run_id=owner.operation_run_id, operation_execution_id=owner.operation_execution_id,
            attempt_id=owner.attempt_id, registration_run_id=owner.registration_run_id,
            registration_execution_id=owner.registration_execution_id, credential_ciphertext=encrypted).returning(model)
        with orm_session(conn) as session:
            return _checkpoint(entity_dict(session.scalar(statement)), cipher)


def prepare_password_recovery(*, candidate_factory: Callable[[], str], intent: str = "password_change",
                               device_replay_provenance: dict | None = None,
                               **owner) -> PrivateCheckpoint:
    """提交前持久化唯一候选；已存在的未完成候选永远复用。"""
    return _prepare_or_resume(owner, candidate_factory, intent, device_replay_provenance)


def resume_password_recovery(*, intent: str | None = None,
                             device_replay_provenance: dict | None = None,
                             allow_prepared_password_add: bool = False,
                             **owner) -> PrivateCheckpoint | None:
    """只恢复待完成候选，允许在原执行结束后交给合法的新执行。"""
    return _prepare_or_resume(owner, None, intent, device_replay_provenance,
                              allow_prepared_password_add=allow_prepared_password_add)


def get_password_recovery(recovery_id: int, **owner) -> PrivateCheckpoint:
    """读取必须仍持有原执行围栏，不能隐式接管。"""
    identity = _owner(owner)
    cipher, _ = _cipher()
    init()
    with _database_errors(), pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        _fence(cur, identity)
        return _checkpoint(_owned_checkpoint(cur, recovery_id, identity), cipher)


def _confirm(cur, row: dict, owner: _Owner, account: dict, attempts: list[dict], payload: dict, key: bytes) -> None:
    candidate = payload["password"]
    _validate_password(owner, account, attempts, payload, key, allow_candidate=True, confirmed=row["state"] == "confirmed")
    if row["state"] == "confirmed":
        return
    extra = _json_object(account.get("extra_json"))
    extra["account_password"] = candidate
    # 注册恢复在取得 Token 前仍保留候选；已登录账号的明确添加/改密回执可以确认。
    extra["account_password_state"] = (
        "confirmed" if owner.purpose == "manual" or str(account.get("access_token") or "").strip()
        else "candidate"
    )
    for alias in ("login_password", "login_password_source", "registration_password"):
        extra.pop(alias, None)
    changes = {"extra_json": json.dumps(extra, ensure_ascii=False), "updated_at": datetime.now(timezone.utc).isoformat()}
    if owner.purpose == "manual":
        changes.update(last_password_auth_status="accepted", last_auth_error_code="")
    for alias in ("account_password", "login_password", "registration_password"):
        if alias in account:
            changes[alias] = candidate
    records.patch_row(records.ACCOUNTS, owner.account_id, changes, conn=cur.connection)
    for attempt in attempts:
        private = _json_object(attempt["private_context"])
        private["password"] = candidate
        history = list(private.get("password_recovery_history") or [])
        history.append({"recovery_id": row["id"], "account_password_version": payload["account_password_version"]})
        private["password_recovery_history"] = history
        statement = update(RegistrationFact).where(RegistrationFact.id == attempt['id']).values(
            private_context=private, updated_at=func.now()).execution_options(synchronize_session=False)
        with orm_session(cur.connection) as session:
            session.execute(statement)
