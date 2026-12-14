"""Sub2API 补传和远端解除关联账本映射。"""
from sqlalchemy import BigInteger, Boolean, DateTime, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.domain_entities import _entity, _fields, _TIMES

Sub2apiJob = _entity('sub2api_sync_jobs', _fields(
    (BigInteger, 'id target_key remote_account_id account_id credential_id task_id run_id'),
    (Text, 'filename backend email generation status stage error_code error trigger'),
    (Integer, 'attempt_count dispatch_no'), (Boolean, 'dispatch_requested'),
    (lambda: JSONB(none_as_null=True), 'credential_scope'),
    (lambda: DateTime(timezone=True), 'next_attempt_at'), _TIMES,
))
Sub2apiDisconnection = _entity('sub2api_deleted_targets', _fields(
    (BigInteger, 'credential_id remote_account_id'), (Text, 'backend'),
    (lambda: DateTime(timezone=True), 'deleted_at restored_at'),
), keys=('credential_id', 'backend', 'remote_account_id'))
