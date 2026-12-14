"""退役清理的持久队列和跨归档身份映射；不反射或创建表。"""
from sqlalchemy import Boolean, DateTime, FetchedValue, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import mapped_column

from core.storage.orm.base import Base


def _queue(name, table, *, archive=False, created=False):
    fields = {
        '__tablename__': table, '__table_args__': {'schema': 'turb'},
        'path': mapped_column(Text, primary_key=True),
        'attempts': mapped_column(Integer, server_default=FetchedValue()),
        'last_error_code': mapped_column(Text, nullable=True),
    }
    if created:
        fields['created_at'] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())
    if archive:
        fields['source_version'] = mapped_column(JSONB, nullable=True)
    return type(name, (Base,), fields)


LogCleanup = _queue('LogCleanup', 'retired_feature_log_cleanup', created=True)
BootstrapCleanup = _queue('BootstrapCleanup', 'retired_feature_bootstrap_cleanup')
ArchiveCleanup = _queue('ArchiveCleanup', 'retired_feature_archive_cleanup', archive=True, created=True)


class ArchiveIdentity(Base):
    __tablename__ = 'retired_feature_archive_identities'
    __table_args__ = {'schema': 'turb'}
    path = mapped_column(Text, primary_key=True)
    kind = mapped_column(Text, primary_key=True)
    identity = mapped_column(Text, primary_key=True)
    uuid = mapped_column(Text, nullable=True)
    task_id = mapped_column(Text, nullable=True)
    task_uuid = mapped_column(Text, nullable=True)
    run_id = mapped_column(Text, nullable=True)
    batch_id = mapped_column(Text, nullable=True)
    source_system = mapped_column(Text, nullable=True)
    source_id = mapped_column(Text, nullable=True)
    retired = mapped_column(Boolean)
