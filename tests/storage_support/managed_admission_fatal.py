"""真实提交完成后的致命回执丢失注入，仅限隔离测试连接。"""
from contextlib import contextmanager
from unittest.mock import patch

from tests.storage_support.isolation import require_isolated


@contextmanager
def lost_committed_ack(failure):
    """先由真实连接完成 COMMIT，再抛出原 BaseException 对象。"""
    require_isolated()
    from core.storage import postgres_connections
    original = postgres_connections._DeadlineConnection.__getattr__
    fired = False

    def getattr_with_commit(connection, name):
        method = original(connection, name)
        if name != "commit":
            return method

        def commit():
            nonlocal fired
            value = method()
            if not fired:
                fired = True
                raise failure
            return value
        return commit

    with patch.object(postgres_connections._DeadlineConnection, "__getattr__", getattr_with_commit):
        yield


@contextmanager
def fail_last_registration(failure, *, count):
    """前缀登记使用真实实现，只在指定末项登记前抛出原 fatal。"""
    require_isolated()
    from core.operations import settlement
    actual, calls = settlement.register_execution, 0

    def register(execution, ticket):
        nonlocal calls
        calls += 1
        if calls == count:
            raise failure
        return actual(execution, ticket)

    with patch.object(settlement, "register_execution", register):
        yield
