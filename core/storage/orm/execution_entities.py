"""执行许可、作用域、等待请求与游标的现存字段映射。"""
from sqlalchemy import BigInteger, Boolean, DateTime, FetchedValue, Integer, SmallInteger, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import mapped_column

from core.storage.orm.base import Base


def _fields(text='', dates='', json='', integer='', bigint='', boolean=''):
    fields = {}
    for names, kind in ((text, Text), (dates, DateTime(timezone=True)), (json, JSONB),
                        (integer, Integer), (bigint, BigInteger), (boolean, Boolean)):
        for name in names.split():
            fields[name] = mapped_column(kind, nullable=True, server_default=FetchedValue())
    return fields


ExecutionPermit = type('ExecutionPermit', (Base,), {
    '__tablename__': 'operation_execution_permits', '__table_args__': {'schema': 'permit'},
    'permit_id': mapped_column(Text, primary_key=True),
    'metadata_payload': mapped_column('metadata', JSONB),
    **_fields(text='execution_key execution_id task_type state release_reason verification_state',
              bigint='run_id policy_revision', json='owner', dates='acquired_at heartbeat_at released_at'),
})
ExecutionScope = type('ExecutionScope', (Base,), {
    '__tablename__': 'operation_execution_permit_scopes', '__table_args__': {'schema': 'permit'},
    'permit_id': mapped_column(Text, primary_key=True),
    'scope_kind': mapped_column(Text, primary_key=True),
    'scope_key': mapped_column(Text, primary_key=True),
    **_fields(integer='units limit_snapshot'),
})
ExecutionRequest = type('ExecutionRequest', (Base,), {
    '__tablename__': 'operation_execution_requests', '__table_args__': {'schema': 'permit'},
    'execution_key': mapped_column(Text, primary_key=True),
    **_fields(text='task_type batch_key', boolean='observed_only', json='scopes blocked_by', dates='created_at seen_at'),
})
ExecutionDispatchCursor = type('ExecutionDispatchCursor', (Base,), {
    '__tablename__': 'operation_execution_dispatch_cursor', '__table_args__': {'schema': 'permit'},
    'id': mapped_column(SmallInteger, primary_key=True),
    **_fields(text='task_type', json='batches'),
})
