"""密码恢复会话与协议缓存的原子持久化和收尾。"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from psycopg.rows import dict_row
from sqlalchemy import func, update
from core.storage.accounts.entities import AccountPasswordRecovery
from core.storage.orm.domain_entities import entity_dict
from core.storage.orm.session import orm_session

from core.storage import postgres as pg, records
from core.storage.accounts import credentials
from core.storage.accounts.password_recoveries.checkpoints import _checkpoint, _confirm
from core.storage.accounts.password_recoveries.ownership import _fence
from core.storage.accounts.password_recoveries.provenance import (
    _normalize_device_replay_provenance,
    _protocol_session_digest,
    _session_context,
    _validate_protocol_session,
)
from core.storage.accounts.password_recoveries.storage import (
    PasswordRecoveryError,
    PrivateCheckpoint,
    _TABLE,
    _cipher,
    _credentials,
    _database_errors,
    _json_object,
    _owned_checkpoint,
    _owner,
    _validate_password,
    init,
)


def save_password_recovery_session(recovery_id: int, *, access_token: str, session_info: dict,
                                   verified_password: str | None = None, auth_method: str = "",
                                   password_auth_status: str = "",
                                   **owner) -> PrivateCheckpoint | None:
    """保存认证会话；明确验证原密码时，原子确认原值并结束未提交的补密码候选。"""
    identity = _owner(owner)
    if identity.purpose != "manual":
        raise PasswordRecoveryError("session_context_invalid")
    _session_context(identity, access_token, session_info)
    if verified_password is not None and password_auth_status != "verified":
        raise PasswordRecoveryError("password_login_confirmation_unverified")
    cipher, key = _cipher() if verified_password is not None else (None, None)
    init()
    with _database_errors(), pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        account, attempts = _fence(cur, identity)
        row = _owned_checkpoint(cur, recovery_id, identity)
        confirmed_checkpoint = None
        if verified_password is not None:
            payload = _credentials(row, cipher)
            if row["state"] != "prepared" or payload.get("intent") != "password_add":
                raise PasswordRecoveryError("password_login_confirmation_not_prepared")
            if not verified_password or verified_password != payload["old_password"]:
                raise PasswordRecoveryError("password_login_confirmation_mismatch")
            _validate_password(identity, account, attempts, payload, key)
            # 此候选从未派发；确认的是本轮实际通过认证的原密码。
            payload["password"] = verified_password
            _confirm(cur, row, identity, account, attempts, payload, key)
            encrypted = cipher.encrypt(json.dumps(payload, ensure_ascii=False).encode()).decode("ascii")
            model = AccountPasswordRecovery
            statement = update(model).where(model.id == int(recovery_id)).values(state='confirmed', version=model.version + 1,
                confirmation='existing_password_login', credential_ciphertext=encrypted, confirmed_at=func.now(),
                updated_at=func.now()).returning(model).execution_options(synchronize_session=False)
            with orm_session(conn) as session:
                confirmed_checkpoint = _checkpoint(entity_dict(session.scalar(statement)), cipher)
            account = records.get_row(records.ACCOUNTS, identity.account_id, conn=cur.connection)
        extra = _json_object(account.get("extra_json"))
        extra["registration_checkpoint"] = "registered"
        extra.pop("registration_pending_reason", None)
        if not credentials.save_session(
            identity.account_id, access_token, session_info=session_info,
            expires_at=session_info.get("expires") or account.get("expires_at"), conn=cur.connection,
        ):
            raise PasswordRecoveryError("database_update_failed")
        changes = {
            "extra_json": json.dumps(extra, ensure_ascii=False),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        if verified_password is not None:
            changes.update(last_password_auth_status="verified", last_auth_error_code="")
            if auth_method:
                changes["last_auth_method"] = auth_method
        records.patch_row(records.ACCOUNTS, identity.account_id, changes, conn=cur.connection)
        return confirmed_checkpoint


def save_manual_password_change_session(
    recovery_id: int,
    *,
    access_token: str,
    session_info: dict,
    protocol_session: dict,
    auth_method: str = "",
    **owner,
) -> None:
    """在待收尾改密检查点的同一事务中保存账号会话和私有协议缓存。"""
    identity = _owner(owner)
    if identity.purpose != "manual":
        raise PasswordRecoveryError("session_context_invalid")
    _session_context(identity, access_token, session_info)
    cipher, key = _cipher()
    init()
    from core.storage.accounts import device_snapshots, protocol_sessions

    device_snapshots.init()
    protocol_sessions.init()
    with _database_errors(), pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        account, attempts = _fence(cur, identity)
        row = _owned_checkpoint(cur, recovery_id, identity)
        payload = _credentials(row, cipher)
        if (row["state"] != "confirmed" or payload.get("intent", "password_change") != "password_change"
                or payload.get("completion_pending") is not True):
            raise PasswordRecoveryError("password_change_completion_not_pending")
        expected_provenance = _normalize_device_replay_provenance(
            payload.get("device_replay_provenance"), required=False
        )
        _validate_protocol_session(
            protocol_session, session_info, identity, expected_provenance, conn=cur.connection,
        )
        _validate_password(identity, account, attempts, payload, key, confirmed=True)
        if not protocol_sessions.save_session(
            identity.account_id, identity.email, protocol_session, conn=cur.connection
        ):
            raise PasswordRecoveryError("protocol_session_persistence_failed")
        payload["protocol_session_digest"] = _protocol_session_digest(protocol_session)
        encrypted = cipher.encrypt(json.dumps(payload, ensure_ascii=False).encode()).decode("ascii")
        model = AccountPasswordRecovery
        statement = update(model).where(model.id == int(recovery_id)).values(credential_ciphertext=encrypted,
            updated_at=func.now()).execution_options(synchronize_session=False)
        with orm_session(conn) as session:
            session.execute(statement)
        if not credentials.save_session(
            identity.account_id, access_token, session_info=session_info,
            expires_at=session_info.get("expires") or account.get("expires_at"), conn=cur.connection,
        ):
            raise PasswordRecoveryError("database_update_failed")
        changes = {"updated_at": datetime.now(timezone.utc).isoformat()}
        if auth_method:
            changes["last_auth_method"] = auth_method
            # A successful reset/login verification clears the stale
            # login-page error that originally required the reset.
            changes.update(last_password_auth_status="verified", last_auth_error_code="")
        records.patch_row(records.ACCOUNTS, identity.account_id, changes, conn=cur.connection)


def complete_manual_password_change(
    recovery_id: int,
    *,
    expected_version: int,
    access_token: str,
    verification_reference: credentials.CredentialReference | None = None,
    **owner,
) -> PrivateCheckpoint:
    """核验后原子收尾；生产传核验前引用，兼容仓储调用可在现有围栏内取得引用。"""
    identity = _owner(owner)
    if identity.purpose != "manual":
        raise PasswordRecoveryError("recovery_owner_mismatch")
    cipher, key = _cipher()
    init()
    from core.storage.accounts import device_snapshots, protocol_sessions

    device_snapshots.init()
    protocol_sessions.init()
    with _database_errors(), pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        account, attempts = _fence(cur, identity)
        row = _owned_checkpoint(cur, recovery_id, identity)
        payload = _credentials(row, cipher)
        if row["state"] != "confirmed" or payload.get("completion_pending") is not True:
            raise PasswordRecoveryError("password_change_completion_not_pending")
        if row["version"] != expected_version:
            raise PasswordRecoveryError("version_conflict")
        if str(account.get("access_token") or "") != str(access_token or ""):
            raise PasswordRecoveryError("session_token_conflict")
        session_info = _json_object(account.get("chatgpt_session"))
        _session_context(identity, access_token, session_info)
        cached_protocol_session = protocol_sessions.load_session(
            identity.account_id, identity.email, conn=cur.connection
        )
        expected_provenance = _normalize_device_replay_provenance(
            payload.get("device_replay_provenance"), required=False
        )
        _validate_protocol_session(
            cached_protocol_session, session_info, identity, expected_provenance, conn=cur.connection,
        )
        if payload.get("protocol_session_digest") != _protocol_session_digest(cached_protocol_session):
            raise PasswordRecoveryError("protocol_session_digest_mismatch")
        _validate_password(identity, account, attempts, payload, key, confirmed=True)
        reference = verification_reference or credentials.current_reference(
            identity.account_id, expected_token=access_token, conn=cur.connection,
        )
        if (reference is None or reference.account_id != identity.account_id
                or reference.expected_token != str(access_token or "").strip()
                or reference.revision != account.get("token_revision")):
            raise PasswordRecoveryError("session_token_conflict")
        if reference is None or not credentials.record_verification(
            reference, outcome="verified", http_status=200, source="password_reset", conn=cur.connection,
        ):
            raise PasswordRecoveryError("session_token_conflict")
        payload["completion_pending"] = False
        encrypted = cipher.encrypt(json.dumps(payload, ensure_ascii=False).encode()).decode("ascii")
        model = AccountPasswordRecovery
        statement = update(model).where(model.id == int(recovery_id)).values(credential_ciphertext=encrypted,
            version=model.version + 1, updated_at=func.now()).returning(model).execution_options(synchronize_session=False)
        with orm_session(conn) as session:
            completed = _checkpoint(entity_dict(session.scalar(statement)), cipher)
        now = datetime.now(timezone.utc).isoformat()
        if not records.patch_row(records.ACCOUNTS, identity.account_id, {
            "live_check_status": "live",
            "live_check_ok": True,
            "live_check_http_status": 200,
            "live_check_error": None,
            "live_checked_at": now,
            "updated_at": now,
        }, conn=cur.connection):
            raise PasswordRecoveryError("database_update_failed")
        return completed
