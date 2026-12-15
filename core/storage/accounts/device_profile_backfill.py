"""从账号已绑定的历史资料显式回填长期档案，不生成新身份。"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select

from core.storage import postgres, runtime_config
from core.storage.accounts import auth_schema, device_profiles, protocol_sessions
from core.storage.accounts import device_profile_codec as codec
from core.storage.accounts.entities import AccountProtocolSession
from core.storage.migrations import legacy_device_payload as legacy
from core.storage.migrations import session_device_profiles as historical_sessions
from core.storage.orm.record_entities import AccountIdentity
from core.storage.orm.session import orm_session


def _session_candidate(session, account_id: int, email: str) -> dict | None:
    model = AccountProtocolSession
    statement = select(model.account_id, model.normalized_email, model.encrypted_payload).where(
        model.account_id == account_id,
    ).with_for_update()
    row = session.execute(statement).mappings().first()
    if row is None:
        return None
    # 复用迁移的只读信封校验。历史材料不恢复会话本身，也不延长会话有效期。
    try:
        source, reason = historical_sessions._device_payload(row, email, runtime_config._cipher())
    except runtime_config.RuntimeConfigStoreError as exc:
        raise codec.DeviceProfileError(exc.code) from None
    except RecursionError:
        raise codec.DeviceProfileError("device_profile_format_invalid") from None
    if reason in {"account_binding_changed", "envelope_binding_invalid"}:
        raise codec.DeviceProfileError("device_profile_binding_conflict")
    if reason == "source_decryption_failed":
        raise codec.DeviceProfileError("decryption_failed")
    if not source or not codec.complete(source):
        return None
    return codec.device_fields(source)


def _candidate(session, account_id: int, email: str, data: dict, required_origin: str | None) -> tuple[dict, str] | None:
    if required_origin in (None, "session_backfill"):
        payload = _session_candidate(session, account_id, email)
        if payload is not None:
            return payload, "session_backfill"
    # 派生表没有邮箱或账号外键，不能凭历史数字 ID 推断当前归属。
    if required_origin not in (None, "legacy_account_data", "legacy_extra_json"):
        return None
    payload, origin, reason = legacy._extract(data)
    if reason or (required_origin and origin != required_origin):
        return None
    if origin == "legacy_extra_json":
        extra = legacy._object(data.get("extra_json"))
        # 不把第三方标识当作归属证明。显式账号指向不明时保留原资料待核验。
        if (extra.get("email") and str(extra["email"]).strip().lower() != email
                or "account_id" in extra and str(extra["account_id"]) != str(account_id)):
            raise codec.DeviceProfileError("device_profile_binding_conflict")
    return payload, origin


def _backfill_locked(session, account_id: int, email: str) -> dict | None:
    fields = ("registration_driver", "extra_json", "device_id", "browser_profile")
    account = select(*(AccountIdentity.data[key].label(key) for key in fields)).where(
        AccountIdentity.id == account_id,
        func.lower(func.trim(AccountIdentity.email)) == email,
    ).with_for_update()
    data = session.execute(account).mappings().first()
    if data is None:
        return None
    existing = device_profiles._locked_profile(session, account_id)
    if existing is not None:
        envelope = codec.decode(existing, account_id, email)
        if codec.complete(envelope["payload"]):
            return codec.project(envelope, existing.source)
    candidate = _candidate(session, account_id, email, dict(data), existing.source if existing else None)
    if candidate is None:
        return None
    payload, origin = candidate
    if not codec.complete(payload) or not device_profiles._save_locked(
        session, account_id, email, payload, origin, datetime.now(timezone.utc), existing=existing,
    ):
        return None
    saved = device_profiles._locked_profile(session, account_id)
    if saved is None:
        raise codec.DeviceProfileError("device_profile_readback_failed")
    envelope = codec.decode(saved, account_id, email)
    if not codec.complete(envelope["payload"]):
        raise codec.DeviceProfileError("device_profile_readback_failed")
    return codec.project(envelope, saved.source)


def backfill_existing_profile(account_id: int, email: str) -> dict | None:
    """仅在显式写路径回填；既有有效档案直接返回副本，绑定冲突拒写。"""
    normalized = str(email or "").strip().lower()
    if not normalized or not account_id:
        return None
    device_profiles.init()
    protocol_sessions.init()
    auth_schema.init()
    try:
        with postgres.connect() as conn, orm_session(conn) as session:
            return _backfill_locked(session, int(account_id), normalized)
    except codec.DeviceProfileError as exc:
        codec.report(exc)
        return None
