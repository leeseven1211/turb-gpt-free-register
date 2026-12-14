"""结算资源、账号租约与许可的固定事务故障，不向测试暴露 SQL 选择器。"""
from contextlib import contextmanager
from unittest.mock import patch
from core.storage import postgres
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated
from tests.storage_support.settlement_transaction_fault import TransactionFault


def lease_fault(handle, *, rollbacks, ack_losses):
    require_isolated()
    return TransactionFault(common._connect, lambda sql, params:
        sql.startswith("DELETE") and '"account_operation_leases"' in sql
        and tuple(params or ()) == (handle.run_id, handle.token),
        rollbacks=rollbacks, ack_losses=ack_losses)


def permit_fault(execution):
    require_isolated()
    return TransactionFault(postgres.connect, lambda sql, params:
        sql.startswith("UPDATE") and '"operation_execution_permits"' in sql
        and "SET released_at=now()" in sql
        and tuple(params or ())[-2:] == (execution.permit_id, execution.execution_id),
        rollbacks=1, ack_losses=1)


def resource_fault(*, rollbacks=0, ack_losses=0):
    require_isolated()
    return TransactionFault(common._connect,
        lambda query, params: query.startswith("UPDATE") and '"operation_resources"' in query,
        rollbacks=rollbacks, ack_losses=ack_losses)


def receipt_fault(*, rollbacks=0, ack_losses=0):
    require_isolated()
    return TransactionFault(common._connect, lambda sql, params:
        sql.startswith("INSERT") and '"operation_settlement_receipts"' in sql,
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
