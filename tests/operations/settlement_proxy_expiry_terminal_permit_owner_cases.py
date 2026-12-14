"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from tests.storage_support import settlement_proxy_expiry_facts as facts
from core.operations.settlement_contracts import OperationSettlementFenced, seal_intent
from core.storage.operations import settlements
from core.storage.proxy import pool
from tests.operations.test_settlement_resource_faults import TransactionFault
from tests.storage_support import settlement_proxy_expiry_terminal_permit_owner_cases_isolated_facts as isolated_facts
from tests.storage_support import settlement_faults as faults


class ProxyExpirySettlementPostgresTestsPart4:
    def test_terminal_permit_owner_must_match_persisted_ticket_before_resource_cas(self):
        for field in ("host_id", "pid", "process_start"):
            with self.subTest(field=field):
                case = self._case()
                pool.release(case.child, reason="original_business_finished")
                self._terminal(case)
                resource_before = self._operation_resource(case)
                proxy_before = self._proxy_snapshot()
                business_before = self._business_snapshot(case)
                with (
                    self._mismatched_permit_owner(case, field),
                    self._owner_state("exited"), self._passive_only(),
                ):
                    self.assertEqual("reconciliation_required", self._run_resource(case)["state"])
                    self.assertEqual(resource_before, self._operation_resource(case))
                    self._assert_blocked(case)
                    self.assertEqual(proxy_before, self._proxy_snapshot())
                    self.assertEqual(business_before, self._business_snapshot(case))

    def test_orphan_permit_owner_must_match_persisted_ticket_before_resource_cas(self):
        for field in ("host_id", "pid", "process_start"):
            with self.subTest(field=field):
                case = self._case()
                pool.release(case.child, reason="original_business_finished")
                self._orphan_disposition(case)
                resource_before = self._operation_resource(case)
                proxy_before = self._proxy_snapshot()
                business_before = self._business_snapshot(case)
                with (
                    self._mismatched_permit_owner(case, field),
                    self._owner_state("exited"), self._passive_only(),
                ):
                    try:
                        confirmation = settlements.confirm_disposition_resources(
                            case.origin, domain=self.domain,
                        )
                    except OperationSettlementFenced:
                        confirmation = None
                    self.assertIsNone(confirmation)
                    self.assertIsNone(settlements.read_receipt(
                        seal_intent(kind="terminal", origin=case.origin, payload={"status": "success"}),
                        domain=self.domain,
                    ))
                    self.assertEqual(resource_before, self._operation_resource(case))
                    self._assert_blocked(case)
                    self.assertEqual(proxy_before, self._proxy_snapshot())
                    self.assertEqual(business_before, self._business_snapshot(case))

    def test_live_superseded_kind_cannot_authorize_new_proxy_resource_cas(self):
        case = self._case()
        pool.release(case.child, reason="original_business_finished")
        original = self._orphan_disposition(case)
        resource_before = self._operation_resource(case)
        proxy_before = self._proxy_snapshot()
        # Change only the independent disposition kind.  The complete
        # legally produced result and its integrity digest remain intact;
        # no callback handoff or actor-stop proof is invented here.
        with facts.scope_7():
            facts.live_superseded_kind_cannot_authorize_new_proxy_resource_cas_facts_9(original)
        try:
            injected = settlements.read_disposition(case.origin, domain=self.domain)
            self.assertEqual("live_superseded", injected["disposition_kind"])
            self.assertEqual(original["result"], injected["result"])
            self.assertEqual(original["result_digest"], injected["result_digest"])
            business_before = self._business_snapshot(case)
            with self._owner_state("exited"), self._passive_only():
                try:
                    confirmation = settlements.confirm_disposition_resources(
                        case.origin, domain=self.domain,
                    )
                except OperationSettlementFenced:
                    confirmation = None
                self.assertIsNone(confirmation)
                self.assertEqual(resource_before, self._operation_resource(case))
                self._assert_blocked(case)
                self.assertEqual(proxy_before, self._proxy_snapshot())
                self.assertEqual(business_before, self._business_snapshot(case))
        finally:
            with isolated_facts.transaction_1():
                isolated_facts.read_or_mutate_1(original)

    def test_resource_commit_ack_loss_retries_readback_without_rewriting_result_or_release(self):
        case = self._case()
        pool.release(case.child, reason="original_business_finished")
        self._terminal(case)
        proxy_before = self._proxy_snapshot()
        business_before = self._business_snapshot(case)
        fault = faults.resource_fault(ack_losses=1)
        with self._owner_state("exited"), self._passive_only():
            with faults.operation_fault(fault):
                first = self._run_resource(case)
            self.assertEqual("pending", first["state"])
            self.assertEqual(1, fault.events.count("committed_ack_lost"))
            committed = self._operation_resource(case)
            self.assertEqual("released", committed["state"])
            self.assertIsNone(self._permit(case)["released_at"])
            self.assertEqual("done", self._run_resource(case)["state"])
            self.assertEqual(committed, self._operation_resource(case))
            self.assertEqual(business_before, self._business_snapshot(case))
            self.assertEqual(proxy_before, self._proxy_snapshot())
            self._close_receipt(case)

    def test_resource_sql_rollback_keeps_original_pending_until_public_retry(self):
        case = self._case()
        pool.release(case.child, reason="original_business_finished")
        self._terminal(case)
        resource_before = self._operation_resource(case)
        proxy_before = self._proxy_snapshot()
        business_before = self._business_snapshot(case)
        fault = faults.resource_fault(rollbacks=1)
        with self._owner_state("exited"), self._passive_only():
            with faults.operation_fault(fault):
                first = self._run_resource(case)
            self.assertEqual("pending", first["state"])
            self.assertEqual("settlement_storage_unavailable", first["error_code"])
            self.assertFalse(first["blocked"])
            failed_job = self._resource_job(case)
            with isolated_facts.transaction_2():
                observed_database_3 = isolated_facts.read_or_mutate_3(failed_job)
                self.assertLessEqual(float(observed_database_3[0]), 5.0)
            self.assertGreater(first["retry_after_seconds"], 0)
            self.assertEqual(["40001"], fault.sqlstates)
            self.assertEqual(1, fault.events.count("sql_rollback"))
            self.assertNotIn("committed_ack_lost", fault.events)
            self.assertEqual(resource_before, self._operation_resource(case))
            job = self._resource_job(case)
            self.assertEqual("pending", job["state"])
            self.assertIsNone(job["completed_at"])
            self._assert_blocked(case)
            self.assertEqual(business_before, self._business_snapshot(case))
            self.assertEqual(proxy_before, self._proxy_snapshot())
            self.assertEqual("done", self._run_resource(case)["state"])
            self.assertEqual("released", self._operation_resource(case)["state"])
            self.assertEqual(business_before, self._business_snapshot(case))
            self.assertEqual(proxy_before, self._proxy_snapshot())
            self._close_receipt(case)
