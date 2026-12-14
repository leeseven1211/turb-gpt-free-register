"""固定领域调用在原真实事务内执行；不向用例传递数据库句柄。"""
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from core.bulk_operations.adapters import submit_chunk
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated

_handles = ContextVar("domain_submission_work_facts", default=None)


@contextmanager
def transaction_1():
    require_isolated()
    with common.connect() as conn, nullcontext() as cur:
        token = _handles.set((conn, cur))
        try:
            yield
        finally:
            _handles.reset(token)


def token_refresh_freezes_preflight_driver_and_preserves_single_email_rule_work_1(value_2, context):
    require_isolated()
    conn, cur = _handles.get()
    return submit_chunk(conn, value_2, context)




def plan_payload_preserves_batch_offset_and_registration_followup_shape_work_3(value_2, context):
    require_isolated()
    conn, cur = _handles.get()
    return submit_chunk(conn, value_2, context)
