"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from unittest.mock import patch
from core.operations.settlement_contracts import seal_intent, thaw
from tests.storage_support import settlement_dependencies_facts as facts
from core.operations import settlement
from core.accounts import completion_dependencies, completion_execution
from core.storage.operations import runtime, settlements, store
from tests.operations.settlement_dependencies_support import (
    existing_child_obligation,
)


class SettlementDependencyPostgresTestsPart1:
    def test_s11_native_waiting_parent_projection_rollback_and_once_confirmation(self):
        from core.operations.settlement_contracts import OperationSettlementPending
        parent = self._new_task("account_completion")
        child = store.create_runtime_task(task_type="live_check", account_id=None,
            email="waiting-child@example.test", parent_task_id=parent["id"],
            trigger="settlement_s11", resource_family="dependency_test")
        self.assertEqual("waiting", store.get_task(parent["id"])["status"])
        execution = self._claim(child)
        origin = {**thaw(execution.settlement_ticket), "lease_requirement": "accountless", "leases": []}
        intent = seal_intent(kind="terminal", origin=origin,
            payload={"status": "success", "result_summary": {"business_writeback": "already_saved"}})
        def submit(original, deadline):
            return settlements.submit_intent(original, domain=execution.settlement_domain, deadline=deadline)
        with patch.object(runtime, "_reconcile_parent_task_cur", side_effect=OSError("parent projection interrupted")):
            with self.assertRaises(OperationSettlementPending):
                settlement.settle(execution, intent, submit)
        self.assertEqual("waiting", store.get_task(parent["id"])["status"])
        self.assertEqual("running", store.get_run(child["run"]["id"])["status"])
        self.assertIsNone(settlements.read_receipt(intent, domain=execution.settlement_domain))
        self._assert_permit_ledger("parent_projection_rollback_pending")
        receipt = settlement.settle(execution, intent, submit)
        settlement.callback_exited(execution)
        settlements.mark_cleanup_handoff(execution.settlement_ticket, domain=execution.settlement_domain)
        self.assertEqual("success", store.get_task(parent["id"])["status"])
        before = (store.get_task(parent["id"]), self._counts(parent, child))
        # Readback must not enter the original native parent projection.
        with patch.object(runtime, "_reconcile_parent_task_cur", side_effect=AssertionError("parent projection replayed")):
            again = settlements.submit_intent(intent, domain=execution.settlement_domain)
        self.assertEqual(receipt["receipt_id"], again["receipt_id"])
        self.assertEqual(before, (store.get_task(parent["id"]), self._counts(parent, child)))
        self.assertEqual(2, before[1][0])
        self.assertEqual(1, before[1][2])
        self._assert_permit_ledger("parent_projection_exact_confirmation")

    def test_s11_fast_child_projection_interruption_and_parent_continuation_ack_loss(self):
        parent, child = self._new_task("account_completion"), self._new_task("password_setup")
        parent_execution, child_execution = self._claim(parent), self._claim(child)
        child_intent, child_receipt = self._finish(child_execution)
        obligation = existing_child_obligation(parent, child)
        self._finish(parent_execution, status="partial_success", obligations=(obligation,))
        # Real child already terminal; fail before handoff projection.
        with patch.object(completion_execution, "apply_settlement_dependency",
                          side_effect=OSError("local dependency projection unavailable")):
            self._drain_cleanup(parent_execution)
        self.assertEqual([], self._dependencies())
        self.assertEqual("partial_success", store.get_task(parent["id"])["status"])
        self.assertEqual("pending", self._jobs(parent_execution, kind="completion_dependency")[0]["state"])
        self._assert_permit_ledger("completion_dependency_projection_pending")
        self._due(parent_execution)
        self._drain_cleanup(parent_execution)
        edge = self._dependencies()[0]
        self.assertEqual("ready", edge["status"])
        self.assertEqual("success", edge["child_status"])
        self.assertEqual(2, self._counts(parent, child)[0])
        # Native continuation commits the new parent Run before its edge ACK.
        # The injected local ACK error returns this same edge to ready.
        claimed = store.claim_task_dependency(edge["id"])
        real_complete = store.complete_task_dependency
        failures = []
        def ack(dependency_id, *, success, error=None):
            if success and not failures:
                failures.append(dependency_id)
                raise OSError("dependency complete ACK unavailable")
            return real_complete(dependency_id, success=success, error=error)
        with patch.object(store, "complete_task_dependency", side_effect=ack):
            completion_dependencies.handle_ready_completion_dependency(claimed)
        self.assertEqual(2, self._counts(parent, child)[1])
        self._assert_permit_ledger("parent_continuation_committed_ack_pending")
        with facts.scope_1():
            facts.s11_fast_child_projection_interruption_and_parent_continuation_ack_loss_facts_7(edge)
        retried = store.claim_task_dependency(edge["id"])
        completion_dependencies.handle_ready_completion_dependency(retried)
        self.assertEqual("completed", self._dependencies()[0]["status"])
        self.assertEqual(2, self._counts(parent, child)[0])  # no second logical child
        self.assertEqual(2, self._counts(parent, child)[1])  # one continuation only
        self.assertEqual(child_receipt["receipt_id"], settlements.read_receipt(
            child_intent, domain=child_execution.settlement_domain)["receipt_id"])
        self._assert_permit_ledger("parent_continuation_exact_confirmation")

    def test_s11_child_after_waiting_edge_retries_exact_ready_projection_after_commit(self):
        parent, child = self._new_task("account_completion"), self._new_task("password_setup")
        parent_execution, child_execution = self._claim(parent), self._claim(child)
        self._finish(parent_execution, status="partial_success", obligations=(existing_child_obligation(parent, child),))
        # Simulate commit-before-ACK on native dependency registration itself.
        original = store.register_task_dependency
        def lost(*args, **kwargs):
            original(*args, **kwargs)
            raise OSError("dependency registration ACK unavailable")
        with patch.object(store, "register_task_dependency", side_effect=lost):
            self._drain_cleanup(parent_execution)
        self.assertEqual(1, len(self._dependencies()))
        self.assertEqual("waiting", self._dependencies()[0]["status"])
        self._assert_permit_ledger("dependency_registration_commit_ack_pending")
        self._due(parent_execution)
        self._drain_cleanup(parent_execution)
        self.assertEqual(1, len(self._dependencies()))
        self.assertEqual("waiting", self._dependencies()[0]["status"])
        _, receipt = self._finish(child_execution)
        with patch.object(runtime, "mark_task_dependency_ready", side_effect=OSError("ready projection unavailable")):
            self._drain_cleanup(child_execution)
        self.assertEqual("success", store.get_run(child["run"]["id"])["status"])
        self.assertEqual("waiting", self._dependencies()[0]["status"])
        self.assertEqual("pending", self._jobs(child_execution, kind="dependency_ready")[0]["state"])
        self.assertFalse(self._jobs(child_execution, kind="dependency_ready")[0]["blocks_permit"])
        settlement.request_release(child_execution)
        settlement._progress(settlement.responsibility(child_execution))
        self.assertTrue(child_execution.released)
        self.assertEqual("pending", self._jobs(child_execution, kind="dependency_ready")[0]["state"])
        self._assert_permit_ledger("child_ready_projection_pending")
        self._due(child_execution)
        self._drain_cleanup(child_execution)
        self.assertEqual("ready", self._dependencies()[0]["status"])
        self.assertEqual(1, len(self._dependencies()))
        self.assertEqual(2, self._counts(parent, child)[0])
        with facts.scope_1():
            observed_9 = facts.s11_child_after_waiting_edge_retries_exact_ready_projection_after_commit_facts_9(child)
            terminal_events = [row["event_uuid"] for row in observed_9]
        self.assertEqual([receipt["transition_event_uuid"]], terminal_events)
        self._assert_permit_ledger("child_ready_projection_exact_confirmation")

    def test_s11_old_parent_obligation_cannot_attach_after_new_parent_run(self):
        parent, child = self._new_task("account_completion"), self._new_task("password_setup")
        parent_execution, child_execution = self._claim(parent), self._claim(child)
        self._finish(parent_execution, status="partial_success", obligations=(existing_child_obligation(parent, child),))
        replacement = store.retry_runtime_task(parent["id"], trigger="explicit_new_parent")
        before = store.get_task(parent["id"])
        self._finish(child_execution)
        self._drain_cleanup(parent_execution)
        self._drain_cleanup(child_execution)
        self.assertEqual([], self._dependencies())
        self.assertEqual(before, store.get_task(parent["id"]))
        self.assertEqual(replacement["id"], store.get_task(parent["id"])["last_run_id"])
        self.assertEqual(2, self._counts(parent, child)[0])
        self._assert_permit_ledger("old_parent_generation_obligation_rejected")
