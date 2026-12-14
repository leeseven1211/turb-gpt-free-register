"""运行时回归使用的有限内部调用，不向测试返回连接或 SQL 能力。"""
from core.storage.operations import legacy_task_store
from tests.storage_support.isolation import require_isolated


def retry_native_runtime_task(task):
    from webui import runtime
    return runtime._retry_native_runtime_task(task)


def retry_live_check_operation(task):
    from core.accounts.liveness import service
    return service._retry_live_check_operation(task)


def retry_token_refresh_operation(task):
    from core.accounts.liveness import service
    return service._retry_token_refresh_operation(task)


def register_runtime_handlers():
    from webui import runtime
    return runtime._register_runtime_handlers()


def execute_operation_handler(task_type, run_id):
    from core.operations import task_gateway
    return task_gateway._execute_operation_handler(task_type, run_id)


def legacy_recovery_exclusions(task_types, *, legacy_source_systems):
    require_isolated()
    from webui import runtime
    return runtime._legacy_recovery_exclusions(task_types, legacy_source_systems=legacy_source_systems)


def create_legacy_task(*, task_type, account_id, email, trigger):
    require_isolated()
    return legacy_task_store.create_task(task_type=task_type, account_id=account_id, email=email, trigger=trigger)


def start_legacy_task(task_id):
    require_isolated()
    return legacy_task_store.start_task(task_id)


def legacy_task(task_id):
    require_isolated()
    return legacy_task_store.get_task(task_id)


def recover_legacy_tasks(*, excluded_account_ids, excluded_source_ids=None):
    require_isolated()
    if excluded_source_ids is None:
        return legacy_task_store.recover_interrupted(excluded_account_ids=excluded_account_ids)
    return legacy_task_store.recover_interrupted(
        excluded_account_ids=excluded_account_ids, excluded_source_ids=excluded_source_ids,
    )


def reset_operations():
    from core.storage.operations import store
    store.reset_ready()


def reset_registration():
    from core.storage import registration
    registration.reset_ready()


def bootstrap_runtime_worker(connection):
    # 此处调用方传旧测试的离线 Connection 替身；不会建立真实连接。
    from core.storage import runtime_workers
    return runtime_workers.ensure_tables(connection)
