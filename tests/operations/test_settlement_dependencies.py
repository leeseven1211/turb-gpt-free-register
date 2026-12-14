"""S11 native dependency settlement acceptance; PG work is root opt-in only.

Imports and ordinary collection are offline. The gated cases use native
claim+permit, finish/receipt, durable cleanup and completion continuation APIs.
Only local repository interruption seams are injected; no remote work is run.
"""
from __future__ import annotations

import os
import time
import unittest
import uuid
from unittest.mock import patch

from core.operations.settlement_contracts import seal_intent, thaw
from tests.storage_support import settlement_dependencies_facts as facts




from tests.operations.settlement_dependencies_existing_child_handoff_cases_1 import SettlementDependencyShapeTestsPart1
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.operations.settlement_dependencies_support import (
    existing_child_obligation,
)

class SettlementDependencyShapeTests(SettlementDependencyShapeTestsPart1, unittest.TestCase):
    pass


if os.getenv("SETTLEMENT_DB_TESTS") == "1":
    from psycopg.rows import dict_row
    from tests.support_pg import PostgresTestCase
    from core.operations import concurrency, settlement
    from core.accounts import completion_dependencies, completion_execution
    from core.storage import postgres
    from core.storage.operations import common, permits, runtime, settlements, store, legacy_task_store

    class _SettlementNativePostgresFixture(PostgresTestCase):
        def setUp(self):
            self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
            self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
            legacy_task_store.init()
            lifecycle.reset_operation_readiness()
            lifecycle.initialize_operation_store()
            lifecycle.initialize_execution_permits()
            previous_thread = settlement._THREAD
            if previous_thread is not None:
                # Native stop_runtime joins its carrier without clearing the
                # reference. Accept that quiescent object, never a live carrier.
                self.assertFalse(previous_thread.is_alive(), settlement.runtime_status())
                previous_thread.join(timeout=0)
                self.assertFalse(previous_thread.is_alive(), settlement.runtime_status())
            counts = settlement.active_counts()
            self.assertTrue(all(value == 0 for value in counts.values()), settlement.runtime_status())
            self.assertFalse(settlement._EXPECTED)
            self.assertEqual(0, settlement._RESERVATIONS)
            self.patches = [patch.object(settlement,name,value) for name,value in (
                ("_REGISTRY",{}),("_EXPECTED",set()),("_REGISTRY_ERROR",""),("_DOMAINS",{}),
                ("_THREAD",None),("_STOP",False),("_STOP_WITH_PENDING",False),("_STARTED",False),
                ("_ADMISSION",None),("_DEADLINE",None),("_SCAN_ERROR",""),("_SCAN_NEXT",{}),
                ("_SCAN_FAILURES",{}))]
            for item in self.patches:
                item.start()
                self.addCleanup(item.stop)
            self.contexts = []
            self.permit_ledger = []
            self.addCleanup(self._close_original_responsibilities)

        def _close_original_responsibilities(self):
            # These PG fixtures own every local ticket they admitted. Drain the
            # actual receipt+cleanup+permit gate before temporary schema reset;
            # a failed acceptance assertion must not hide pending ownership.
            for execution in self.contexts:
                item=settlement.responsibility(execution)
                if item.released:
                    continue
                if item.intent is None:
                    self._finish(execution,status="attention_required")
                settlement.callback_exited(execution)
                settlement.request_release(execution,reason="s11_test_teardown")
            self.assertTrue(settlement.start_runtime())
            self.assertTrue(settlement.drain_runtime(time.monotonic()+5),settlement.runtime_status())
            self.assertTrue(settlement.stop_runtime(time.monotonic()+1),settlement.runtime_status())
            self.assertEqual(0,settlement.active_counts()["registered"])
            self.assertFalse(settlement._EXPECTED)
            self._assert_permit_ledger("native_teardown_released")

        def _new_task(self, kind):
            return store.create_runtime_task(task_type=kind, account_id=None,
                source_system="webui_runtime", source_id=uuid.uuid4().hex,
                email="dependency-synthetic@example.test", trigger="settlement_s11",
                resource_family="dependency_test", data={})

        def _claim(self, task, *, started=True):
            run_id = int(task["run"]["id"])
            execution_id = uuid.uuid4().hex
            key = f"operation_run:{run_id}"
            # Real admission transaction creates immutable ticket and claims the
            # Run on its own connection. Only deterministic local policy input
            # is supplied; no fixture inserts permits/tickets by hand.
            admitted = permits.try_admit(
                execution_key=key, task_type="account_setup_retry", execution_id=execution_id,
                run_id=run_id, batch_key="", owner=permits.current_owner(), metadata={},
                policy=lambda conn: ([{"kind": "global", "key": "deployment", "limit": 20}], 1, []),
                claim=lambda conn, owner: store.claim_run(run_id, execution_id=owner,
                    worker_pid=os.getpid(), conn=conn),
            )
            self.assertIn("permit_id", admitted, admitted)
            domain = admitted["settlement_domain"]
            execution = concurrency.ExecutionContext(
                admitted["permit_id"], execution_id, key, "account_setup_retry",
                admitted["claimed_run"], domain_schema=domain.permit_schema,
                _domain_url=domain.database_url, settlement_ticket=admitted["settlement_ticket"],
                settlement_domain=domain,
            )
            settlement.register_execution(execution, execution.settlement_ticket)
            if started:
                self.assertTrue(settlement.callback_started(execution))
            self.contexts.append(execution)
            self._assert_permit_ledger("admitted")
            return execution

        def _assert_permit_ledger(self, stage):
            """Account for each original permit, including compensation tails."""
            if not self.contexts:
                return
            domain = self.contexts[0].settlement_domain
            permit_table = (
                f"{postgres.quote_identifier(domain.permit_schema)}."
                f"{postgres.quote_identifier('operation_execution_permits')}"
            )
            scope_table = (
                f"{postgres.quote_identifier(domain.permit_schema)}."
                f"{postgres.quote_identifier('operation_execution_permit_scopes')}"
            )
            with common.settlement_scope(domain), common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"SELECT permit_id,execution_id,execution_key,run_id,metadata,released_at "
                            f"FROM {permit_table} ORDER BY permit_id")
                rows = [dict(row) for row in cur.fetchall()]
                cur.execute(f"SELECT permit_id,scope_kind,scope_key,units,limit_snapshot "
                            f"FROM {scope_table} ORDER BY permit_id,scope_kind,scope_key")
                scopes = [dict(row) for row in cur.fetchall()]
            expected = {execution.permit_id: execution for execution in self.contexts}
            self.assertEqual(set(expected), {row["permit_id"] for row in rows}, stage)
            self.assertEqual(set(expected), {row["permit_id"] for row in scopes}, stage)
            self.assertEqual(len(expected), len(scopes), stage)
            active = set()
            for row in rows:
                execution = expected[row["permit_id"]]
                ticket = thaw(execution.settlement_ticket)
                actual_ticket = common._decode(row["metadata"])["settlement_ticket"]
                self.assertEqual(ticket, actual_ticket, stage)
                self.assertEqual(
                    (execution.execution_id, execution.execution_key, ticket["run_id"]),
                    (row["execution_id"], row["execution_key"], row["run_id"]), stage,
                )
                if row["released_at"] is None:
                    active.add(row["permit_id"])
            self.assertEqual(
                {execution.permit_id for execution in self.contexts if not execution.released},
                active, stage,
            )
            occupied = 0
            for scope in scopes:
                self.assertEqual(("global", "deployment", 1, 20),
                    (scope["scope_kind"], scope["scope_key"], scope["units"], scope["limit_snapshot"]), stage)
                if scope["permit_id"] in active:
                    occupied += int(scope["units"])
            self.assertEqual(len(active), occupied, stage)
            self.assertLessEqual(occupied, 20, stage)
            self.permit_ledger.append({
                "stage": stage, "limit": 20, "occupied": occupied,
                "permits": [{
                    "permit_id": row["permit_id"], "execution_id": row["execution_id"],
                    "run_id": row["run_id"], "active": row["permit_id"] in active,
                } for row in rows],
            })

        def _finish(self, execution, *, status="success", obligations=()):
            origin = {**thaw(execution.settlement_ticket), "lease_requirement": "accountless", "leases": []}
            intent = seal_intent(kind="terminal", origin=origin,
                payload={"status": status, "result_summary": {
                    "completed_steps": ["saved-parent-step"],
                    **({"awaiting_steps": ["existing_child"]} if status == "partial_success" else {}),
                }}, obligations=obligations)
            receipt = settlement.settle(execution, intent, lambda original, deadline:
                settlements.submit_intent(original, domain=execution.settlement_domain, deadline=deadline))
            settlement.callback_exited(execution)
            settlements.mark_cleanup_handoff(execution.settlement_ticket,
                domain=execution.settlement_domain)
            self._assert_permit_ledger("receipt_and_handoff_confirmed")
            return intent, receipt

        def _jobs(self, execution, *, kind=None):
            with common.settlement_scope(execution.settlement_domain), common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"SELECT * FROM {common._table('operation_settlement_cleanup')} WHERE permit_id=%s ORDER BY id",
                    (execution.permit_id,))
                rows = [dict(row) for row in cur.fetchall()]
            return [row for row in rows if kind is None or row["action_kind"] == kind]

        def _due(self, execution):
            with common.settlement_scope(execution.settlement_domain), common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {common._table('operation_settlement_cleanup')} SET next_attempt_at=now() WHERE permit_id=%s AND state='pending'",
                    (execution.permit_id,))

        def _drain_cleanup(self, execution, *, maximum=16):
            results = []
            for _ in range(maximum):
                result = settlements.run_cleanup_once(domain=execution.settlement_domain,
                    permit_id=execution.permit_id, execution_id=execution.execution_id,
                    deadline=time.monotonic() + 5)
                if result is None:
                    break
                results.append(result)
            return results

        def _dependencies(self):
            with facts.scope_1():
                observed_1 = facts._dependencies_facts_1()
                return [dict(row) for row in observed_1]

        def _counts(self, parent, child):
            with facts.scope_1():
                observed_3 = facts._counts_facts_3()
                tasks = int(observed_3["n"])
                observed_4 = facts._counts_facts_4(parent)
                runs = int(observed_4["n"])
                observed_5 = facts._counts_facts_5(child)
                events = int(observed_5["n"])
            return tasks, runs, events

    from tests.operations.settlement_dependencies_s11_native_waiting_cases_2 import SettlementDependencyPostgresTestsPart1

    class SettlementDependencyPostgresTests(SettlementDependencyPostgresTestsPart1, _SettlementNativePostgresFixture):
        pass
else:
    from tests.operations.settlement_dependencies_root_exclusive_native_cases_3 import SettlementDependencyPostgresTestsPart1

    @unittest.skip("root-exclusive SETTLEMENT_DB_TESTS=1 required for native PG acceptance")
    class SettlementDependencyPostgresTests(SettlementDependencyPostgresTestsPart1, unittest.TestCase):
        pass
