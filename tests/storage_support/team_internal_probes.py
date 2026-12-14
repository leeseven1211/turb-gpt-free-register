"""Team 初始化及原始任务域切换的固定测试接缝。"""
from contextlib import contextmanager
from core.storage.operations import common
from core.storage.teams import schema
from tests.storage_support.isolation import require_isolated


@contextmanager
def captured_operation_schema(operation_schema):
    require_isolated()
    from types import SimpleNamespace
    token = common._SETTLEMENT_DOMAIN.set(SimpleNamespace(operation_schema=operation_schema))
    try:
        yield
    finally:
        common._SETTLEMENT_DOMAIN.reset(token)


def apply_schema_parts(token):
    return schema._apply(token)
