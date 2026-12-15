"""账号长期档案的原子写入与只读查询，短期会话独立保存。"""
from __future__ import annotations

import threading
from datetime import datetime, timezone

from psycopg.errors import UndefinedTable
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert

from core.storage import postgres as postgres_store, records as record_store
from core.storage.accounts import device_profile_codec as codec
from core.storage.accounts.entities import AccountDeviceProfile
from core.storage.orm.record_entities import AccountIdentity
from core.storage.orm.session import orm_session

_TABLE = "account_device_profiles"
_READY_KEY = ""
_LOCK = threading.RLock()


def _now(value=None):
    value = value or datetime.now(timezone.utc)
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def init() -> None:
    global _READY_KEY
    key = (postgres_store.database_url(), postgres_store.schema_name())
    with _LOCK:
        if _READY_KEY == key:
            return
        record_store.init()
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {postgres_store.qualified(_TABLE)} (
                    account_id BIGINT PRIMARY KEY REFERENCES {postgres_store.qualified('registered_accounts')}(id) ON DELETE CASCADE,
                    normalized_email TEXT NOT NULL,
                    encrypted_payload TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT '',
                    last_used_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
            """)
        _READY_KEY = key


def _lock_account(session, account_id, email):
    account = select(AccountIdentity.id).where(
        AccountIdentity.id == account_id, func.lower(func.trim(AccountIdentity.email)) == email,
    ).with_for_update()
    return session.scalar(account) is not None


def _locked_profile(session, account_id):
    return session.scalar(select(AccountDeviceProfile).where(
        AccountDeviceProfile.account_id == account_id,
    ).execution_options(populate_existing=True).with_for_update())


def _insert(session, account_id, email, payload, origin, now):
    envelope = {
        "version": 1, "account_id": account_id, "email": email, "updated_at": now.isoformat(),
        "payload": {**payload, "profile_tier": codec.tier(origin)},
    }
    statement = insert(AccountDeviceProfile).values(
        account_id=account_id, normalized_email=email, source=origin,
        encrypted_payload=codec.encode(envelope), last_used_at=now, updated_at=now,
    ).on_conflict_do_nothing(index_elements=[AccountDeviceProfile.account_id])
    return session.scalar(statement.returning(AccountDeviceProfile.account_id)) is not None


def _replace(session, row, envelope, now, *, used=False):
    envelope["updated_at"] = now.isoformat()
    values = dict(normalized_email=envelope["email"], encrypted_payload=codec.encode(envelope), updated_at=now)
    if used:
        values["last_used_at"] = max(now, row.last_used_at)
    session.execute(update(AccountDeviceProfile).where(
        AccountDeviceProfile.account_id == row.account_id,
    ).values(**values).execution_options(synchronize_session=False))


def _touch(session, row, now):
    if now > row.last_used_at:
        session.execute(update(AccountDeviceProfile).where(
            AccountDeviceProfile.account_id == row.account_id,
        ).values(last_used_at=now).execution_options(synchronize_session=False))
    return True


def _save_locked(session, account_id, email, payload, origin, now, *, existing, used=False):
    if existing is None:
        return _insert(session, account_id, email, payload, origin, now)
    envelope = codec.decode(existing, account_id, email)
    current = envelope["payload"]
    if existing.source != origin or current["device_id"] != payload["device_id"]:
        return False
    if codec.complete(current):
        if not codec.complete(payload) or codec.device_fields(current) != payload:
            return False
        return _touch(session, existing, now) if used else True
    if not origin or not codec.fill_missing(current, payload):
        return False
    _replace(session, existing, envelope, now, used=used)
    return True


def save_profile(
    account_id: int,
    email: str,
    source: dict,
    *,
    origin: str = "",
    now=None,
    overwrite: bool = True,
) -> bool:
    """首次保存或同源补全；overwrite=False 只允许首次插入。"""
    email = str(email or "").strip().lower()
    origin = str(origin or "").strip()
    payload = codec.device_fields(source)
    if not email or not payload or len(origin) > 64:
        return False
    init()
    current, account_id = _now(now), int(account_id)
    try:
        with postgres_store.connect() as conn, orm_session(conn) as session:
            if not _lock_account(session, account_id, email):
                return False
            # 首写只需账号锁和条件插入，冲突后才读取并锁定已有行。
            if _insert(session, account_id, email, payload, origin, current):
                return True
            row = _locked_profile(session, account_id)
            if row is None:
                return False
            if not overwrite:
                codec.decode(row, account_id, email)
                return False
            return _save_locked(session, account_id, email, payload, origin, current, existing=row, used=True)
    except codec.DeviceProfileError as exc:
        codec.report(exc)
        return False


def load_profile(account_id: int, email: str) -> dict | None:
    """只读，不初始化。缺表只处理本次查询明确引用的冷启动关系。"""
    email = str(email or "").strip().lower()
    if not email:
        return None
    account_id = int(account_id)
    model = AccountDeviceProfile
    statement = select(model).join(AccountIdentity, AccountIdentity.id == model.account_id).where(
        model.account_id == account_id, func.lower(func.trim(AccountIdentity.email)) == email,
    )
    try:
        with postgres_store.connect() as conn, orm_session(conn) as session:
            row = session.scalar(statement)
            if row is None:
                return None
            return codec.project(codec.decode(row, account_id, email), row.source)
    except UndefinedTable as exc:
        # 此处只读事务及连接上下文均已退出；不得在失败的事务里探测或建表。
        schema = postgres_store.schema_name()
        if _READY_KEY == (postgres_store.database_url(), schema):
            raise
        detail = exc.diag.message_primary or ""
        if any(f'"{schema}.{name}"' in detail for name in (_TABLE, AccountIdentity.__tablename__)):
            return None
        raise
    except codec.DeviceProfileError as exc:
        codec.report(exc)
        return None


def touch_last_used(account_id: int, email: str) -> bool:
    """只对绑定有效的完整档案推进使用时间。"""
    email, account_id = str(email or "").strip().lower(), int(account_id)
    if not email:
        return False
    init()
    try:
        with postgres_store.connect() as conn, orm_session(conn) as session:
            if not _lock_account(session, account_id, email):
                return False
            row = _locked_profile(session, account_id)
            if row is None or not codec.complete(codec.decode(row, account_id, email)["payload"]):
                return False
            return _touch(session, row, _now())
    except codec.DeviceProfileError as exc:
        codec.report(exc)
        return False


def save_secondary_profile(account_id: int, email: str, kernel: str, source: dict) -> bool:
    """保存独立副档案，不替换主身份或改变其使用时间。"""
    email, account_id = str(email or "").strip().lower(), int(account_id)
    fields = codec.device_fields(source)
    if not email or kernel != "rust" or not codec.complete(fields):
        return False
    init()
    try:
        with postgres_store.connect() as conn, orm_session(conn) as session:
            if not _lock_account(session, account_id, email):
                return False
            row = _locked_profile(session, account_id)
            if row is None:
                return False
            envelope = codec.decode(row, account_id, email)
            payload = envelope["payload"]
            if not codec.complete(payload):
                return False
            slots = payload.setdefault("secondary_profiles", {})
            if kernel in slots:
                slot = slots[kernel]
                return isinstance(slot, dict) and codec.complete(slot) and codec.device_fields(slot) == fields
            now = _now()
            slots[kernel] = {**fields, "updated_at": now.isoformat()}
            _replace(session, row, envelope, now)
            return True
    except codec.DeviceProfileError as exc:
        codec.report(exc)
        return False


def rebind_email_in_transaction(account_id: int, *, old_email: str, new_email: str, conn) -> None:
    """调用方已持有账号锁，遇到不可读或不匹配的档案必须中止整笔换绑。"""
    before, after = old_email.strip().lower(), new_email.strip().lower()
    if not before or not after or before == after:
        raise codec.DeviceProfileError("device_profile_binding_conflict")
    with orm_session(conn) as session:
        row = _locked_profile(session, account_id)
        if row is None:
            return
        envelope = codec.decode(row, account_id, before)
        envelope["email"] = after
        _replace(session, row, envelope, _now())


def remember_session(account_id: int, email: str, session_payload: dict, *, origin: str = "") -> bool:
    """从会话缓存（cookies + 设备字段）里抽出设备层长期保存。"""
    if not account_id or not isinstance(session_payload, dict):
        return False
    try:
        return save_profile(account_id, email, session_payload, origin=origin)
    except Exception:
        return False


def forget(account_id: int, email: str) -> None:
    init()
    statement = delete(AccountDeviceProfile).where(AccountDeviceProfile.account_id == int(account_id),
        AccountDeviceProfile.normalized_email == str(email or '').strip().lower()).execution_options(synchronize_session=False)
    with postgres_store.connect() as conn, orm_session(conn) as session:
        session.execute(statement)
