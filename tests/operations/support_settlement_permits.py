"""结算许可测试共用的离线事务和执行上下文。"""
from __future__ import annotations
from contextlib import ExitStack
import threading
import unittest
from unittest.mock import patch
from core.operations import concurrency, permit_lifecycle, settlement
from core.storage.operations import permits


class _Database:
    """Stateful SQL boundary for permit release/recovery, with no actual connection."""
    def __init__(self, rows):
        self.autocommit = False
        self.rows = rows
        self.writes = []
        self.last = ""
        self.params = ()
        self.rowcount = 0
        self.queries = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def cursor(self, **_):
        return self

    def execute(self, query, params=None):
        self.last, self.params = str(query), params
        self.queries.append((self.last, params))
        self.rowcount = 0
        if "SET released_at=now()" in self.last:
            reason, permit_id, execution_id = params
            for row in self.rows:
                if row["permit_id"] == permit_id and row["execution_id"] == execution_id and not row.get("released_at"):
                    row.update(released_at=True, release_reason=reason)
                    self.rowcount += 1
        if self.last.lstrip().startswith("UPDATE"):
            self.writes.append((self.last, params))

    def fetchall(self):
        return self.rows

    def fetchone(self):
        if "to_regclass" in self.last:
            return ("present",)
        if "WHERE permit_id=%s AND execution_id=%s" in self.last:
            return next((row for row in self.rows if (row["permit_id"], row["execution_id"]) == tuple(self.params)), None)
        if "SELECT task_uuid FROM" in self.last:
            return {"task_uuid": "task-original"}
        if "SELECT task_type, batches" in self.last:
            return {"task_type": "", "batches": {}}
        return None


class _AdmissionDatabase(_Database):
    def __init__(self):
        super().__init__([])
        self.ticket = None
        self.claimed = False

    def transaction(self):
        return self

    def execute(self, query, params=None):
        super().execute(query, params)
        if "INSERT INTO" in self.last and "operation_execution_permits" in self.last:
            import json
            self.ticket = json.loads(params[-1]).get("settlement_ticket")
            self.claimed_before_insert = self.claimed


class SettlementPermitFixture(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(permits.postgres, "database_url", return_value="postgresql://offline/settlement"))
        self.stack.enter_context(patch.object(permits.postgres, "schema_name", return_value="permit_original"))
        self.stack.enter_context(patch.object(permits.postgres, "connect", side_effect=AssertionError("offline: unexpected database checkout")))
        self.stack.enter_context(patch.object(permits, "_LOCAL_EXITS", set()))
        self.stack.enter_context(patch.object(permit_lifecycle, "_RELEASE_PENDING", {}))
        self.stack.enter_context(patch.object(permit_lifecycle, "_REGISTRATION_FAILED", threading.Event(), create=True))
        self.stack.enter_context(patch.object(settlement, "responsibility", return_value=None, create=True))
        self.stack.enter_context(patch.object(settlement, "release_eligible", return_value=False, create=True))
        self.stack.enter_context(patch.object(settlement, "request_release", create=True))

    def execution(self, participating=True):
        context = concurrency.ExecutionContext("permit-original", "execution-original", "operation_run:7", "plan_check",
                                               {"id": 7, "run_uuid": "run-original", "task_id": 3})
        context.settlement_ticket = {"ticket_id": "ticket-original"} if participating else None
        return context

    def row(self, **changes):
        owner = {"host_id": permits._HOST_ID, "pid": 101, "process_start": "original-start", "thread_id": -1}
        ticket = {"version": 1, "ticket_id": "ticket-original", "domain_id": "domain-original",
                  "operation_schema": "operation_original", "permit_schema": "permit_original",
                  "run_id": 7, "run_uuid": "run-original", "execution_id": "execution-original",
                  "permit_id": "permit-original", "owner": {key: value for key, value in owner.items() if key != "thread_id"}}
        return {"permit_id": "permit-original", "execution_id": "execution-original", "owner": owner,
                "metadata": {"settlement_ticket": ticket}, **changes}

    def recover(self, row, **patches):
        database = _Database([row])
        with ExitStack() as stack:
            stack.enter_context(patch.object(permits, "ensure_tables"))
            stack.enter_context(patch.object(permits.postgres, "connect", return_value=database))
            stack.enter_context(patch.object(permits, "_owner_process_start", return_value="original-start"))
            stack.enter_context(patch.object(permits.os, "getpid", return_value=101))
            stack.enter_context(patch.object(permits.os, "kill"))
            stack.enter_context(patch.object(permits, "_cleanup_blocks_permit", return_value=True, create=True))
            for key, value in patches.items():
                stack.enter_context(patch.object(permits, key, **value))
            result = permits.recover_execution_permits()
        return result, database

    def admit(self, key="operation_run:7", metadata=None, claimed=None):
        database = _AdmissionDatabase()
        claimed = claimed or {"id": 7, "task_id": 3, "run_uuid": "run-original", "execution_id": "execution-original"}
        def claim(conn, execution_id):
            self.assertIs(database, conn)
            self.assertEqual("execution-original", execution_id)
            database.claimed = True
            return claimed
        with patch.object(permits.postgres, "connect", return_value=database), \
                patch.object(permits, "ensure_tables"):
            result = permits.try_admit(
                execution_key=key, task_type="plan_check", execution_id="execution-original", run_id=7,
                batch_key="", owner={"host_id": "offline-host", "pid": 101, "process_start": "original-start"},
                metadata=metadata or {}, policy=lambda conn: ([], 11, []), claim=claim,
            )
        return result, database
