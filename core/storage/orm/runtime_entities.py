"""运行配置、Worker 和兼容集合的显式实体；表仍由原迁移拥有。"""
from sqlalchemy import BigInteger, Boolean, DateTime, SmallInteger, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import mapped_column

from core.storage.orm.base import Base


class RuntimeWorker(Base):
    __tablename__ = 'runtime_workers'
    __table_args__ = {'schema': 'turb'}
    instance_id = mapped_column(Text, primary_key=True)
    owner_nonce = mapped_column(Text)
    generation = mapped_column(BigInteger)
    host = mapped_column(Text)
    pid = mapped_column(BigInteger)
    process_start = mapped_column(Text)
    mode = mapped_column(Text)
    release = mapped_column(Text)
    heartbeat_at = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())
    status = mapped_column(JSONB)


class RuntimeConfigMeta(Base):
    __tablename__ = 'runtime_config_meta'
    __table_args__ = {'schema': 'turb'}
    id = mapped_column(SmallInteger, primary_key=True)
    active = mapped_column(Boolean, server_default='false')
    revision = mapped_column(BigInteger, server_default='0')


class RuntimeConfigValue(Base):
    __tablename__ = 'runtime_config_values'
    __table_args__ = {'schema': 'turb'}
    key = mapped_column(Text, primary_key=True)
    value_encrypted = mapped_column(Text)
    updated_revision = mapped_column(BigInteger)
    updated_at = mapped_column(DateTime(timezone=True), server_default=func.now())


class RuntimeConfigHistory(Base):
    __tablename__ = 'runtime_config_history'
    __table_args__ = {'schema': 'turb'}
    revision = mapped_column(BigInteger, primary_key=True)
    key = mapped_column(Text, primary_key=True)
    old_value_encrypted = mapped_column(Text, nullable=True)
    new_value_encrypted = mapped_column(Text)
    source = mapped_column(Text)
    changed_at = mapped_column(DateTime(timezone=True), server_default=func.now())


class AppCollection(Base):
    __tablename__ = 'app_collections'
    __table_args__ = {'schema': 'turb'}
    name = mapped_column(Text, primary_key=True)
    payload = mapped_column(JSONB)
    updated_at = mapped_column(DateTime(timezone=True), server_default=func.now())
