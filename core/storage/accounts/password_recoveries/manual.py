"""手工改密的待收尾检查点读取和恢复。"""
from __future__ import annotations

import json

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import PoolTimeout
from sqlalchemy import func, select, update
from core.storage.accounts.entities import AccountPasswordRecovery
from core.storage.orm.domain_entities import entity_dict
from core.storage.orm.operation_entities import OperationRun
from core.storage.orm.session import orm_session

from core.storage import postgres as pg
from core.storage.accounts.password_recoveries.checkpoints import _checkpoint
from core.storage.accounts.password_recoveries.ownership import _fence, _operation_task_id, _takeover
from core.storage.accounts.password_recoveries.provenance import (
    _normalize_device_replay_provenance,
    _same_device_replay_provenance,
)
from core.storage.accounts.password_recoveries.storage import (
    PasswordRecoveryError,
    PrivateCheckpoint,
    _TABLE,
    _cipher,
    _completion_task_ids,
    _credentials,
    _database_errors,
    _owner,
    _validate_password,
    init,
)


def resume_manual_password_change(*, device_replay_provenance: dict | None = None,
                                  **owner) -> PrivateCheckpoint | None:
    """优先恢复本任务已确认改密，否则接管唯一待收尾改密。"""
    identity = _owner(owner)
    if identity.purpose != "manual":
        raise PasswordRecoveryError("recovery_owner_mismatch")
    expected_provenance = _normalize_device_replay_provenance(
        device_replay_provenance, required=device_replay_provenance is not None
    )
    cipher, key = _cipher()
    init()
    with _database_errors(), pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        account, attempts = _fence(cur, identity)
        current_task_id = _operation_task_id(cur, identity.operation_run_id)
        model = AccountPasswordRecovery
        statement = select(model).where(model.account_id == identity.account_id, model.email == identity.email,
            model.purpose == 'manual', model.state == 'confirmed').with_for_update()
        with orm_session(conn) as session:
            rows = [entity_dict(row) for row in session.scalars(statement)]
        candidates = []
        for row in rows:
            payload = _credentials(row, cipher)
            task_ids = _completion_task_ids(payload)
            is_p1 = "completion_pending" in payload and bool(task_ids)
            pending = payload.get("completion_pending")
            if (payload.get("intent", "password_change") == "password_change" and is_p1
                    and (pending is True or pending is False and current_task_id in task_ids)):
                candidates.append((row, payload))
        if not candidates:
            return None
        associated = [
            item for item in candidates
            if current_task_id in _completion_task_ids(item[1])
        ]
        if associated:
            candidates = associated
        else:
            candidates = [item for item in candidates if item[1].get("completion_pending") is True]
        if not candidates:
            return None
        if expected_provenance is not None:
            matched = []
            for item in candidates:
                stored_provenance = _normalize_device_replay_provenance(
                    item[1].get("device_replay_provenance"), required=False
                )
                if stored_provenance is None:
                    continue
                if _same_device_replay_provenance(stored_provenance, expected_provenance):
                    matched.append(item)
            if not matched:
                if any(not _normalize_device_replay_provenance(
                        item[1].get("device_replay_provenance"), required=False
                ) for item in candidates):
                    raise PasswordRecoveryError("recovery_source_binding_missing")
                raise PasswordRecoveryError("recovery_source_binding_conflict")
            candidates = matched
        if len(candidates) != 1:
            raise PasswordRecoveryError("recovery_ambiguous")
        row, payload = candidates[0]
        stored_provenance = _normalize_device_replay_provenance(
            payload.get("device_replay_provenance"), required=False
        )
        if expected_provenance is not None:
            if stored_provenance is None:
                raise PasswordRecoveryError("recovery_source_binding_missing")
            if not _same_device_replay_provenance(stored_provenance, expected_provenance):
                raise PasswordRecoveryError("recovery_source_binding_conflict")
        _validate_password(identity, account, attempts, payload, key, confirmed=True)
        taken = _takeover(cur, row, identity)
        task_ids = _completion_task_ids(payload)
        if current_task_id not in task_ids:
            task_ids.append(current_task_id)
            payload["completion_task_ids"] = task_ids
            encrypted = cipher.encrypt(json.dumps(payload, ensure_ascii=False).encode()).decode("ascii")
            statement = update(model).where(model.id == int(taken['id'])).values(credential_ciphertext=encrypted,
                updated_at=func.now()).returning(model).execution_options(synchronize_session=False)
            with orm_session(conn) as session:
                taken = entity_dict(session.scalar(statement))
        return _checkpoint(taken, cipher)


def has_manual_password_change_checkpoint(
    account_id: int,
    email: str,
    *,
    task_id: int | None = None,
    operation_run_id: int | None = None,
    operation_execution_id: str | None = None,
) -> bool:
    """只读探针：只为仍需收尾的改密候选返回 True。

    未确认候选以及 ``completion_pending`` 候选始终需要进入 reset。已确认且
    已收尾的历史候选只有在其 completion task 与当前 durable task 相同时才
    允许继续 reset，避免新的普通 Roxy 改密任务被历史记录接管。
    """
    try:
        account_id = int(account_id)
        normalized = str(email or "").strip().casefold()
        if account_id < 1 or not normalized:
            return False
        current_task_id = int(task_id) if task_id is not None else None
        if current_task_id is not None and current_task_id < 1:
            current_task_id = None
        run_id = int(operation_run_id) if operation_run_id is not None else None
        if run_id is not None and run_id < 1:
            run_id = None
        execution_id = str(operation_execution_id or "").strip() or None
        cipher, _ = _cipher()
        with _database_errors(), pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            if run_id is not None:
                with orm_session(conn) as session:
                    run = session.execute(select(OperationRun.task_id, OperationRun.execution_id).where(
                        OperationRun.id == run_id)).mappings().first()
                if not run:
                    raise PasswordRecoveryError("manual_password_change_checkpoint_identity_invalid")
                if execution_id and run.get("execution_id") != execution_id:
                    raise PasswordRecoveryError("manual_password_change_checkpoint_identity_mismatch")
                resolved_task_id = run.get("task_id")
                if (current_task_id is not None and resolved_task_id != current_task_id):
                    raise PasswordRecoveryError("manual_password_change_checkpoint_identity_mismatch")
                if current_task_id is None and isinstance(resolved_task_id, int) and resolved_task_id > 0:
                    current_task_id = resolved_task_id
            model = AccountPasswordRecovery
            statement = select(model.account_id, model.email, model.state, model.credential_ciphertext).where(
                model.account_id == account_id, func.lower(model.email) == normalized, model.purpose == 'manual').order_by(model.id.desc())
            with orm_session(conn) as session:
                rows = [dict(row) for row in session.execute(statement).mappings()]
            for row in rows:
                payload = _credentials(row, cipher)
                if payload.get("intent", "password_change") != "password_change":
                    continue
                completion_pending = payload.get("completion_pending")
                if row.get("state") != "confirmed" or completion_pending is True:
                    return True
                if completion_pending is not False:
                    continue
                completion_task_ids = _completion_task_ids(payload)
                if current_task_id is not None and current_task_id in completion_task_ids:
                    return True
        return False
    except PasswordRecoveryError:
        raise
    except (psycopg.Error, PoolTimeout) as exc:
        raise PasswordRecoveryError(
            f"database_{getattr(exc, 'sqlstate', None) or type(exc).__name__}"
        ) from None
    except (TypeError, ValueError):
        raise PasswordRecoveryError("manual_password_change_checkpoint_lookup_invalid") from None
