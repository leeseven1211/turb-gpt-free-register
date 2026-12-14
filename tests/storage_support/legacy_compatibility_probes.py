"""历史兼容建数与缓存观察的有限入口；不返回表或连接能力。"""
from contextlib import contextmanager
from unittest.mock import patch
from core import db, operation_task_store, account_task_store
from core.storage import records
from core.storage.operations import schema
from tests.storage_support.isolation import require_isolated


@contextmanager
def observe_export_schedule():
    require_isolated()
    with patch.object(db.compat_export, 'schedule') as schedule:
        yield schedule


def legacy_cache_keys():
    require_isolated()
    return schema._READY_KEY, account_task_store._READY_KEY, records._READY_KEY


def effective_operation_schema():
    return operation_task_store._schema_name()


@contextmanager
def observe_operation_init_schema():
    with patch.object(operation_task_store, 'init', side_effect=operation_task_store._schema_name) as initialize:
        yield initialize


def initialize_registration_schema():
    require_isolated()
    from core.storage import registration
    registration.init()


def new_registration_row(*, email_source, job_type='registration', parent_job_id=None,
                         root_job_id=None, retry_attempt=0, retry_action=None, email=None,
                         account_id=None, batch_id=None, batch_index=None, batch_size=None,
                         batch_workers=None, data=None):
    require_isolated()
    return db._new_job_row(email_source=email_source, job_type=job_type,
        parent_job_id=parent_job_id, root_job_id=root_job_id, retry_attempt=retry_attempt,
        retry_action=retry_action, email=email, account_id=account_id, batch_id=batch_id,
        batch_index=batch_index, batch_size=batch_size, batch_workers=batch_workers, data=data)
