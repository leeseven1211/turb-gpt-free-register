"""注册事实的完整映射；操作投影继续复用旧 schema 的基础 Attempt 映射。"""
from sqlalchemy import BigInteger, DateTime, FetchedValue, Integer, MetaData, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import mapped_column

from core.storage.orm.base import Base
from core.storage.orm.operation_entities import RegistrationAttempt


class _RegistrationBase(Base):
    __abstract__ = True
    metadata = MetaData()


# 完整事实映射只在 registration.init 完成新增字段后使用。基础映射及其
# columns() 不受新增字段影响，兼容只初始化 operation schema 的历史数据库。
_attempt_table = RegistrationAttempt.__table__.to_metadata(_RegistrationBase.metadata)
for _name, _kind in (
    ('root_job_id', BigInteger), ('email', Text), ('email_source', Text),
    ('email_lease_id', Text), ('driver', Text), ('resume_policy', Text),
    ('active_execution_id', Text), ('heartbeat_at', DateTime(timezone=True)),
    ('terminal_at', DateTime(timezone=True)), ('private_context', JSONB(none_as_null=True)),
):
    from sqlalchemy import Column
    _attempt_table.append_column(Column(_name, _kind, server_default=FetchedValue()))


class RegistrationFact(_RegistrationBase):
    __table__ = _attempt_table


def _entity(name, table, *, text='', bigint='', integer='', dates='', json=''):
    fields = {'__tablename__': table, '__table_args__': {'schema': 'turb'},
              'id': mapped_column(BigInteger, primary_key=True)}
    for names, kind in ((text, Text), (bigint, BigInteger), (integer, Integer),
                        (dates, DateTime(timezone=True)), (json, JSONB(none_as_null=True))):
        for key in names.split():
            fields[key] = mapped_column(kind, nullable=True, server_default=FetchedValue())
    return type(name, (_RegistrationBase,), fields)


RegistrationRun = _entity(
    'RegistrationRun', 'registration_runs',
    text='run_uuid action_type status execution_id error_code error_message',
    bigint='attempt_id job_id duration_ms', integer='run_no worker_pid',
    dates='heartbeat_at started_at completed_at created_at', json='result_summary data',
)
RegistrationEvent = _entity(
    'RegistrationEvent', 'registration_events',
    text='event_uuid execution_id checkpoint event_type level message',
    bigint='attempt_id run_id job_id', dates='created_at', json='detail',
)
