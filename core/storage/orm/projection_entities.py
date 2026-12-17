"""持久兼容投影队列的显式实体映射。"""
from core.storage.orm.operation_entities import _entity

OperationProjectionRequest = _entity(
    'OperationProjectionRequest', 'operation_projection_requests',
    bigint='batch_id task_id job_id source_version', dates='requested_at',
)

OperationProjectionQueue = _entity(
    'OperationProjectionQueue', 'operation_projection_queue',
    text='reason source_system source_id status worker_id last_error', bigint='batch_id source_version',
    integer='attempts consecutive_failures', boolean='dirty',
    dates='requested_at dirty_requested_at available_at started_at completed_at created_at updated_at',
)
