"""结算资源、账号租约与许可的固定事务故障，不向测试暴露 SQL 选择器。"""
from contextlib import contextmanager
from unittest.mock import patch
from core.storage import postgres
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated
from tests.storage_support.settlement_transaction_fault import TransactionFault
from tests.storage_support import settlement_fault_matchers as matchers


def lease_fault(handle, *, rollbacks, ack_losses):
    require_isolated()
    return TransactionFault(common._connect, lambda sql, params:
        matchers.lease_delete(sql, params, handle.run_id, handle.token),
        rollbacks=rollbacks, ack_losses=ack_losses)


def acquired_step_lease_fault(captured, *, rollbacks, ack_losses):
    """等原生回调捕获租约后，仅对该 run/token 的删除注入故障。"""
    require_isolated()
    def matches(sql, params):
        handle = captured.get("lease")
        return handle is not None and matchers.lease_delete(sql, params, handle.run_id, handle.token)
    return TransactionFault(common._connect, matches, rollbacks=rollbacks, ack_losses=ack_losses)


def permit_fault(execution):
    require_isolated()
    return TransactionFault(postgres.connect, lambda sql, params:
        matchers.permit_release(sql, params, execution.permit_id, execution.execution_id),
        rollbacks=1, ack_losses=1)


def resource_fault(*, rollbacks=0, ack_losses=0):
    require_isolated()
    return TransactionFault(common._connect,
        lambda query, params: matchers.targets(query, "update", "operation_resources"),
        rollbacks=rollbacks, ack_losses=ack_losses)


def receipt_fault(*, rollbacks=0, ack_losses=0):
    require_isolated()
    return TransactionFault(common._connect, lambda sql, params:
        matchers.targets(sql, "insert", "operation_settlement_receipts"),
        rollbacks=rollbacks, ack_losses=ack_losses)


@contextmanager
def operation_fault(fault):
    require_isolated()
    with patch.object(common, "_connect", side_effect=fault.connect):
        yield


@contextmanager
def permit_connection_fault(fault):
    require_isolated()
    with patch.object(postgres, "connect", side_effect=fault.connect):
        yield


def unknown_sqlstate_error():
    """固定未知 SQLSTATE 合成异常，不向调用者暴露驱动动态查找能力。"""
    from psycopg import errors
    return errors.lookup("XX000")("private")
