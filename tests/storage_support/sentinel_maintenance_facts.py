"""Sentinel 维护测试的固定隔离建表、真实 Worker 入场和回滚动作。"""
from tests.storage_support.isolation import require_isolated


def prepare_database(monkeypatch, schema):
    require_isolated(schema)
    from core.storage import postgres
    postgres.reset_cache()
    postgres.ensure_schema()
    from core.storage import records
    from core import account_task_store
    from core.storage.operations import permits, store

    records.reset_ready()
    records.init()
    monkeypatch.setattr(account_task_store, "_SCHEMA", schema)
    monkeypatch.setattr(account_task_store, "_READY_KEY", "")
    account_task_store.init()
    store.init()
    permits.ensure_tables()
    # 后续测试会替换 subprocess.Popen；先固定真实 owner 身份，避免把 ps 核验
    # 也误送进下载用的子进程替身。
    permits.current_owner()


def execute_check(task_type, run_id):
    require_isolated()
    from core.operations import task_gateway
    return task_gateway._execute_operation_handler(task_type, run_id)


def admit_check(run):
    require_isolated()
    from core.operations import task_gateway
    return task_gateway.admit_operation_run(run)


def rollback_check(context):
    require_isolated()
    from core.operations import task_gateway
    return task_gateway.rollback_admission(context, reason="executor_submit_failed")


def operation_run(run_id):
    require_isolated()
    from core.storage.operations import store
    return store.get_run(run_id)
