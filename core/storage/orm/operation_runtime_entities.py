"""任务运行时资源、租约和依赖映射，无关系、DDL 或自动加载。"""
from sqlalchemy import BigInteger, DateTime, FetchedValue, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import mapped_column

from core.storage.orm.base import Base


def _fields(text='', dates='', json='', integer='', bigint=''):
    fields = {}
    for names, kind in ((text, Text), (dates, DateTime(timezone=True)), (json, JSONB),
                        (integer, Integer), (bigint, BigInteger)):
        for name in names.split():
            fields[name] = mapped_column(kind, nullable=True, server_default=FetchedValue())
    return fields


AccountOperationLease = type('AccountOperationLease', (Base,), {
    '__tablename__': 'account_operation_leases', '__table_args__': {'schema': 'turb'},
    'account_id': mapped_column(BigInteger, primary_key=True),
    'resource_family': mapped_column(Text, primary_key=True),
    **_fields(text='lease_token', bigint='run_id', dates='acquired_at heartbeat_at expires_at cancel_requested_at'),
})
OperationResource = type('OperationResource', (Base,), {
    '__tablename__': 'operation_resources', '__table_args__': {'schema': 'turb'},
    'id': mapped_column(BigInteger, primary_key=True),
    **_fields(text='resource_uuid resource_type provider external_id state', bigint='run_id',
              dates='acquired_at released_at', json='detail'),
})
OperationDependency = type('OperationDependency', (Base,), {
    '__tablename__': 'operation_task_dependencies', '__table_args__': {'schema': 'turb'},
    'id': mapped_column(BigInteger, primary_key=True),
    **_fields(text='parent_source_system parent_source_id child_source_system child_source_id '
                  'dependency_type status child_status last_error', json='payload child_result',
              dates='created_at updated_at ready_at next_attempt_at completed_at', integer='attempts'),
})
OperationBatchItem = type('OperationBatchItem', (Base,), {
    '__tablename__': 'operation_batch_items', '__table_args__': {'schema': 'turb'},
    'id': mapped_column(BigInteger, primary_key=True),
    **_fields(bigint='batch_id task_id run_id', integer='ordinal', dates='created_at'),
})
