"""组写容量与公平的隔离策略、等待账本和写入集合观测。"""
from contextlib import contextmanager
from unittest.mock import patch
from cryptography.fernet import Fernet

from sqlalchemy import delete, update
from sqlalchemy.dialects.postgresql import insert

from core.storage.operations import managed_admission_batch, permits, store
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionDispatchCursor as Cursor, ExecutionRequest as Request
from core.storage.orm.operation_bulk_models import OperationBatchControl as Control
from tests.storage_support.isolation import require_isolated

_TEST_ENCRYPTION_KEY = Fernet.generate_key().decode()


@contextmanager
def policy_limits(*, global_workers, type_workers, batch_ids, batch_workers):
    require_isolated()
    import os
    from config.concurrency import policy_values
    from core.storage import runtime_config
    values = policy_values({})
    values.update(GLOBAL_TASK_WORKERS=global_workers, ACCOUNT_PLAN_CHECK_WORKERS=type_workers)
    with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": _TEST_ENCRYPTION_KEY}):
        runtime_config.write_values({key: str(value) for key, value in values.items()}, activate=True, source="test")
        with store._connect() as conn:
            entities.change(conn, update(Control).where(Control.batch_id.in_(batch_ids)).values(desired_workers=batch_workers))
        yield


def seed_waiters(runs, *, global_workers, type_workers, batch_workers, last_batch=""):
    require_isolated()
    permits.ensure_tables()
    rows = []
    for run in runs:
        scopes = [{"kind": "global", "key": "deployment", "limit": global_workers},
                  {"kind": "type", "key": "plan_check", "limit": type_workers},
                  {"kind": "account", "key": f"{run['account_id']}:{run['resource_family']}", "limit": 1},
                  {"kind": "batch", "key": f"operation:{run['batch_id']}", "limit": batch_workers}]
        rows.append(dict(execution_key=f"operation_run:{run['id']}", task_type="plan_check",
                         batch_key=f"operation:{run['batch_id']}", scopes=scopes, blocked_by=[], observed_only=False))
    with store._connect() as conn:
        entities.change(conn, insert(Request).values(rows))
        entities.change(conn, update(Cursor).where(Cursor.id == 1).values(
            task_type="", batches={"plan_check": str(last_batch)} if last_batch else {}))


@contextmanager
def group_write_sizes():
    require_isolated()
    actual, sizes = managed_admission_batch._write, []

    def write(conn, values, **kwargs):
        sizes.append(len(values))
        return actual(conn, values, **kwargs)

    with patch.object(managed_admission_batch, "_write", write):
        yield sizes


def clear_waiters(runs):
    """仅清当前子场景留下的请求，不让下一维容量用例继承公平队列。"""
    require_isolated()
    keys = [f"operation_run:{run['id']}" for run in runs]
    with store._connect() as conn:
        entities.change(conn, delete(Request).where(Request.execution_key.in_(keys)))
