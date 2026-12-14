"""设备快照显式映射，字段与既有迁移一致，不暴露会话对象。"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String, func, or_, select
from sqlalchemy.orm import Mapped, mapped_column

from core.storage.orm.base import Base
from core.storage.orm.session import orm_session


class AccountIdentity(Base):
    __tablename__ = 'registered_accounts'
    __table_args__ = {'schema': 'turb'}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    email: Mapped[str] = mapped_column(String)


class DeviceSnapshot(Base):
    __tablename__ = 'account_device_snapshots'
    __table_args__ = {'schema': 'turb'}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    account_id: Mapped[int] = mapped_column(BigInteger)
    normalized_email: Mapped[str] = mapped_column(String)
    capture_kind: Mapped[str] = mapped_column(String)
    registration_driver: Mapped[str | None] = mapped_column(String, nullable=True)
    profile_driver: Mapped[str] = mapped_column(String)
    snapshot_digest: Mapped[str] = mapped_column(String)
    encrypted_payload: Mapped[str] = mapped_column(String)
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


def _row(entity: DeviceSnapshot) -> dict:
    return {column.key: getattr(entity, column.key) for column in DeviceSnapshot.__table__.columns}


def snapshot_rows(connection, account_id, email, *, capture_kind=None, driver=None) -> list[dict]:
    statement = select(DeviceSnapshot).join(
        AccountIdentity, AccountIdentity.id == DeviceSnapshot.account_id,
    ).where(
        DeviceSnapshot.account_id == account_id,
        DeviceSnapshot.normalized_email == email,
        func.lower(func.trim(AccountIdentity.email)) == email,
    )
    if capture_kind is not None:
        statement = statement.where(DeviceSnapshot.capture_kind == capture_kind)
    if driver is not None:
        field = (DeviceSnapshot.registration_driver if capture_kind == 'registration'
                 else DeviceSnapshot.profile_driver)
        statement = statement.where(field == driver)
    statement = statement.order_by(
        func.coalesce(DeviceSnapshot.captured_at, DeviceSnapshot.created_at).desc(),
        DeviceSnapshot.id.desc(),
    )
    with orm_session(connection) as session:
        return [_row(entity) for entity in session.scalars(statement)]


def find_existing(session, account_id, email, kind, digest) -> dict | None:
    statement = select(DeviceSnapshot).where(
        DeviceSnapshot.account_id == account_id,
        DeviceSnapshot.normalized_email == email,
        DeviceSnapshot.capture_kind == kind,
        or_(DeviceSnapshot.snapshot_digest == digest, DeviceSnapshot.capture_kind == 'registration'),
    )
    entity = session.scalar(statement)
    return _row(entity) if entity is not None else None


def insert_snapshot(session, values: dict) -> dict:
    entity = DeviceSnapshot(**values)
    session.add(entity)
    session.flush()
    return _row(entity)
