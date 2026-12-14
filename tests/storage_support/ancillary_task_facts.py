"""代理、界面与运行时测试所需的有限任务准备入口。"""
from contextlib import contextmanager
from unittest.mock import patch

from core.storage.operations import store, legacy_task_store, permits
from core.storage import registration
from tests.storage_support.isolation import require_isolated


def create_runtime_task(**parameters):
    require_isolated()
    allowed = {'task_type', 'account_id', 'email', 'source_system', 'source_id', 'data'}
    if parameters.keys() - allowed:
        raise TypeError('任务夹具不接受额外参数')
    return store.create_runtime_task(**parameters)


@contextmanager
def observed_run_task_links():
    require_isolated()
    with patch.object(store, "get_run_task_links", create=True,
                      wraps=getattr(store, "get_run_task_links", None)) as links:
        yield links


def default_settlement_domain():
    require_isolated()
    return permits._settlement_domain()


def initialize_operations(*, reset=False):
    require_isolated()
    if reset:
        store.reset_ready()
    store.init()


def initialize_registration(*, reset=False):
    require_isolated()
    if reset:
        registration.reset_ready()
    registration.init()


@contextmanager
def isolated_legacy_schema(schema, *, suppress_sync=False):
    require_isolated(schema)
    with patch.object(legacy_task_store, "_SCHEMA", schema), patch.object(
        legacy_task_store, "_READY_KEY", ""
    ):
        if suppress_sync:
            with patch.object(legacy_task_store, "_sync_operation_task"):
                legacy_task_store.init()
                yield
        else:
            legacy_task_store.init()
            yield


def recover_interrupted_live_checks(*, excluded_account_ids):
    require_isolated()
    from core import db
    return db.recover_interrupted_live_checks(excluded_account_ids=excluded_account_ids)


def recover_interrupted_registration_jobs(*, excluded_account_ids, excluded_source_ids):
    require_isolated()
    from core import db
    with patch.object(db, "_sync_operation_job"):
        return db.recover_interrupted_registration_jobs(
            excluded_account_ids=excluded_account_ids, excluded_source_ids=excluded_source_ids,
        )
