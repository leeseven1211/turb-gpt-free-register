"""界面任务契约测试的有限内部执行入口。"""
from tests.storage_support.isolation import require_isolated


def handle_claimed_bulk_mutation(context):
    require_isolated()
    from core.operations import bulk_mutation_worker
    return bulk_mutation_worker._handle_claimed_bulk_mutation(context)


def operation_run(run_id):
    require_isolated()
    from core.storage.operations import store
    return store.get_run(run_id)


def claim_operation_run(run_id, execution_id):
    require_isolated()
    from core.storage.operations import store
    return store.claim_run(run_id, execution_id=execution_id, worker_pid=123)


def claimed_operation_context(run, execution_id):
    from core.operations import task_gateway
    return task_gateway.OperationHandlerContext(run, execution_id=execution_id)
