"""结算许可测试共用的离线事务和执行上下文。"""
from __future__ import annotations
from tests.storage_support import permit_admission_contract_probe as admission_probe
from contextlib import ExitStack
import threading
import re
import unittest
from unittest.mock import patch
from core.operations import concurrency, permit_lifecycle, settlement
from core.storage.operations import permits
from tests.storage_support import settlement_orm_boundary as offline_orm


from tests.storage_support.permit_offline_database import _Database, _AdmissionDatabase


class SettlementPermitFixture(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(offline_orm.compiled_boundary())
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
        claimed = claimed or {"id": 7, "task_id": 3, "run_uuid": "run-original", "execution_id": "execution-original"}
        def observe_claim(same_connection, execution_id):
            self.assertTrue(same_connection)
            self.assertEqual("execution-original", execution_id)
        return admission_probe.admit_original_claim(key=key, metadata=metadata or {}, claimed=claimed,
                                                     observe_claim=observe_claim)
