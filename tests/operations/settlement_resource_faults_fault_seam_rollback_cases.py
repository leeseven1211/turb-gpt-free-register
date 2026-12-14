"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import contextmanager
from unittest.mock import patch
import pytest
from core.operations import task_gateway as gateway
from core.storage import postgres
from tests.operations.settlement_resource_faults_support import (
    ROLLBACK_SQL,
    TransactionFault,
)


def test_fault_seam_rollback_occurs_inside_transaction_and_ack_after_commit():
    """Offline seam oracle checks transaction ordering, not product success."""
    from psycopg import OperationalError
    trace = []

    class Cursor:
        rowcount = 1
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            return False
        def execute(self, sql, params=None):
            trace.append(sql)
            if sql == ROLLBACK_SQL:
                raise ArithmeticError("offline SQL error")

    class Connection:
        def cursor(self):
            return Cursor()

    @contextmanager
    def original():
        trace.append("begin")
        try:
            yield Connection()
        except Exception:
            trace.append("rollback")
            raise
        else:
            trace.append("commit")

    fault = TransactionFault(original, lambda sql, params: sql == "DELETE original",
                             rollbacks=1, ack_losses=1)
    with pytest.raises(ArithmeticError):
        with fault.connect() as conn, conn.cursor() as cur:
            cur.execute("DELETE original")
    assert trace == ["begin", "DELETE original", ROLLBACK_SQL, "rollback"]
    trace.clear()
    with pytest.raises(OperationalError):
        with fault.connect() as conn, conn.cursor() as cur:
            cur.execute("DELETE original")
    assert trace == ["begin", "DELETE original", "commit"]
    assert fault.events == ["matched_sql", "sql_rollback", "matched_sql",
                            "transaction_committed", "committed_ack_lost"]
    trace.clear()
    with fault.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT successor")
    assert trace == ["begin", "SELECT successor", "commit"]


def test_native_lease_offline_retains_handle_for_three_failures_and_unknown_ack():
    """Native handle semantics only; fake ledger is not PostgreSQL evidence."""
    from core.operations import task_gateway as gateway
    from core.storage import postgres
    ledger = {(7, "original"): True}
    attempts = []

    class Store:
        def release_account_lease(self, run_id, token):
            attempts.append((run_id, token))
            if len(attempts) <= 3:
                raise OSError("offline exact DELETE failed")
            if len(attempts) == 4:
                ledger.pop((run_id, token))
                ledger[(8, "successor")] = True
                raise OSError("offline committed DELETE ACK unknown")
            return bool(ledger.pop((run_id, token), False))

    with patch.object(postgres, "connect", side_effect=AssertionError("offline DB forbidden")), \
            patch.object(gateway, "_operation", return_value=Store()):
        handle = gateway.OperationLease(run_id=7, account_id=9,
            resource_family="offline", token="original")
        try:
            for _ in range(4):
                with pytest.raises(OSError):
                    handle.release()
                assert not handle.released
                assert handle.state == "release_pending"
                assert handle.token == "original"
            assert handle.release()
            assert handle.released
            assert not handle._heartbeat_thread.is_alive()
            assert ledger == {(8, "successor"): True}
            assert attempts == [(7, "original")] * 5
        finally:
            handle._heartbeat_stop.set()
            handle._heartbeat_thread.join(1)
