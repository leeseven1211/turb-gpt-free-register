"""结算恢复的许可、释放凭据与原执行归属。"""
from __future__ import annotations
from tests.storage_support import internal_value_observations as values
import unittest
import json
from contextlib import ExitStack
from unittest.mock import patch
from core.storage.operations import common, permits, recovery, schema, settlements
from core.storage.operations import bulk, bulk_schema
from tests.operations.support_recovery_cursor import _RecoveryDatabase
from tests.storage_support import settlement_orm_boundary as offline_orm


class SettlementRecoveryPolicyTests(unittest.TestCase):
    def setUp(self):
        self.db = _RecoveryDatabase()
        self.stack = ExitStack()
        self.stack.enter_context(offline_orm.compiled_boundary())
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(schema, "init_operation_schema"))
        self.stack.enter_context(patch.object(recovery, "_SETTLEMENT_RECOVERY_CURSOR", {}))
        self.stack.enter_context(patch.object(common, "_connect", return_value=self.db))
        self.stack.enter_context(patch.object(permits, "_settlement_domain", return_value=self.db.domain))
        self.stack.enter_context(patch.object(permits, "_ticket_liveness", return_value="exited"))
        self.stack.enter_context(patch.object(permits, "owner_liveness", return_value="exited"))
        self.stack.enter_context(patch.object(permits, "recover_execution_permits",
                                             return_value={"released": 0, "alive": 0, "unverified": 0}))
        self.stack.enter_context(patch.object(permits, "release", side_effect=self.db.release))
        self.stack.enter_context(patch.object(permits, "admission_lock"))
        self.stack.enter_context(patch.object(recovery.bulk_execution, "lock_run", return_value=None))
        self.stack.enter_context(patch.object(recovery.bulk_execution, "changed"))
        self.stack.enter_context(patch.object(bulk, "record_managed_change"))
        self.stack.enter_context(patch.object(recovery._projection, "_refresh_batches"))
        self.stack.enter_context(patch.object(settlements, "run_cleanup_once", return_value=None))
        self.stack.enter_context(patch.object(common.postgres_store, "connect",
                                             side_effect=AssertionError("offline unexpected PostgreSQL")))

    def test_dead_process_without_receipt_recovers_while_keeping_original_permit_until_commit(self):
        recovered = recovery.recover_interrupted_runtime_runs()
        self.assertEqual("interrupted", self.db.run["status"])
        self.assertEqual(1, recovered)
        self.assertTrue(self.db.permit["released_at"])
        self.assertFalse(self.db.released_in_transaction)
        self.assertFalse(self.db.disposition["result"]["original_intent_committed"])
        self.assertEqual(1, len(self.db.events))

    def test_preflight_staleness_never_bypasses_default_fifteen_minutes(self):
        self.db.run["heartbeat_stale"] = False
        result = recovery.recover_participating_executions(stale_after_seconds=1)
        self.assertEqual(0, result["recovered"])
        self.assertEqual("running", self.db.run["status"])
        self.assertIsNone(self.db.permit["released_at"])
        stale_queries = [(sql, params) for sql, params in self.db.queries if "AS heartbeat_stale" in sql]
        self.assertEqual(900, stale_queries[0][1][0])

    def test_valid_original_lease_keeps_execution_and_capacity(self):
        self.db.leases = [{"lease_token": "old-token", "valid": True}]
        result = recovery.recover_participating_executions()
        self.assertEqual(0, result["recovered"])
        self.assertEqual("running", self.db.run["status"])
        self.assertIsNone(self.db.disposition)
        self.assertIsNone(self.db.permit["released_at"])

    def test_live_process_cannot_be_recovered_from_thread_or_exit_marker(self):
        with patch.object(permits, "owner_liveness", return_value="alive"):
            result = recovery.recover_participating_executions()
        self.assertEqual(0, result["recovered"])
        self.assertEqual("running", self.db.run["status"])
        self.assertEqual([], self.db.events)
        self.assertIsNone(self.db.permit["released_at"])

    def test_unknown_owner_is_retained_even_with_stale_heartbeat(self):
        with patch.object(permits, "owner_liveness", return_value="unverified"):
            result = recovery.recover_participating_executions()
        self.assertEqual(0, result["recovered"])
        self.assertIsNone(self.db.disposition)

    def test_orphan_physical_resource_is_classified_but_does_not_free_capacity(self):
        self.db.resources = [{"id": 12, "resource_uuid": "original-proxy", "resource_type": "proxy_lease",
                              "external_id": "lease-old", "state": "acquired", "detail": {}}]
        result = recovery.recover_participating_executions()
        self.assertEqual(1, result["recovered"])
        self.assertEqual("interrupted", self.db.run["status"])
        self.assertEqual("reconciliation_required", self.db.resources[0]["state"])
        self.assertEqual("cleanup_pending", self.db.disposition["result"]["resource_disposition"])
        self.assertIsNone(self.db.permit["released_at"])

    def test_sms_cancel_pending_retains_capacity_and_snapshots_exact_resource_identity(self):
        self.db.resources = [{"id": 18, "resource_uuid": "original-sms-resource",
                              "resource_type": "sms_activation", "external_id": "activation-old",
                              "state": "cancel_pending", "detail": {"execution_id": "execution-old"}}]
        recovery.recover_participating_executions()
        proof = self.db.disposition["result"]
        self.assertEqual("cleanup_pending", proof["resource_disposition"])
        self.assertIsNone(self.db.permit["released_at"])
        self.assertEqual([{"resource_id": 18, "resource_uuid": "original-sms-resource",
                           "resource_type": "sms_activation", "external_id": "activation-old",
                           "execution_id": "execution-old", "state": "cancel_pending"}],
                         proof.get("resources"))

    def test_later_confirmed_original_resource_release_appends_proof_without_rewriting_disposition(self):
        self.db.resources = [{"id": 18, "resource_uuid": "original-sms-resource",
                              "resource_type": "sms_activation", "external_id": "activation-old",
                              "state": "cancel_pending", "detail": {"execution_id": "execution-old"}}]
        recovery.recover_participating_executions()
        before = json.loads(json.dumps(self.db.disposition))
        self.assertIsNone(self.db.permit["released_at"])
        self.db.resources[0]["state"] = "released"
        recovery.recover_participating_executions()
        self.assertTrue(self.db.permit["released_at"])
        self.assertEqual(before, self.db.disposition)
        self.assertEqual("original-sms-resource", self.db.resource_confirmation["resources"][0]["resource_uuid"])
        self.assertEqual(1, len(self.db.events))

    def test_different_resource_identity_cannot_confirm_old_disposition_or_release(self):
        self.db.resources = [{"id": 18, "resource_uuid": "original-sms-resource",
                              "resource_type": "sms_activation", "external_id": "activation-old",
                              "state": "cancel_pending", "detail": {"execution_id": "execution-old"}}]
        recovery.recover_participating_executions()
        self.db.resources[0].update(state="released", resource_uuid="replacement-resource")
        recovery.recover_participating_executions()
        self.assertIsNone(self.db.permit["released_at"])
        self.assertIsNone(self.db.resource_confirmation)

    def test_later_new_nonreleased_resource_keeps_old_disposition_pending(self):
        self.db.resources = [{"id": 18, "resource_uuid": "original-sms-resource",
                              "resource_type": "sms_activation", "external_id": "activation-old",
                              "state": "cancel_pending", "detail": {"execution_id": "execution-old"}}]
        recovery.recover_participating_executions()
        self.db.resources[0]["state"] = "released"
        self.db.resources.append({"id": 19, "resource_uuid": "new-unreleased-resource",
                                  "resource_type": "sms_activation", "external_id": "new-activation",
                                  "state": "cancel_pending", "detail": {"execution_id": "execution-old"}})
        recovery.recover_participating_executions()
        self.assertIsNone(self.db.permit["released_at"])
        self.assertIsNone(self.db.resource_confirmation)

    def test_possible_remote_write_keeps_unknown_actual_result_separate(self):
        self.db.run["data"] = {"remote_intent": {"kind": "remote_write", "state": "started", "action": "payment"}}
        recovery.recover_participating_executions()
        self.assertEqual("attention_required", self.db.run["status"])
        self.assertEqual("request_unknown", self.db.disposition["result"]["result_summary"]["outcome"])
        self.assertFalse(self.db.disposition["result"]["original_intent_committed"])

    def test_new_task_attempt_does_not_receive_old_run_projection(self):
        self.db.task["last_run_id"] = 8
        recovery.recover_participating_executions()
        self.assertEqual("running", self.db.task["status"])
        self.assertEqual("interrupted", self.db.run["status"])
        dependency_writes = [sql for sql, _ in self.db.queries
                             if sql.startswith("UPDATE") and "operation_task_dependencies" in sql]
        self.assertEqual([], dependency_writes)

    def test_new_execution_without_original_receipt_cannot_be_classified(self):
        self.db.run["execution_id"] = "new-execution"
        result = recovery.recover_participating_executions()
        self.assertEqual(0, result["recovered"])
        self.assertEqual("running", self.db.run["status"])
        self.assertIsNone(self.db.disposition)

    def test_old_defer_receipt_preserves_new_execution_even_when_stale(self):
        self.db.run.update(execution_id="new-execution", status="running")
        self.db.receipt = {"id": 45}
        recovery.recover_participating_executions()
        self.assertEqual("new-execution", self.db.run["execution_id"])
        self.assertEqual("running", self.db.run["status"])
        self.assertIsNone(self.db.disposition)
        self.assertTrue(self.db.permit["released_at"])
        self.assertEqual([], self.db.events)

    def test_disposition_ack_loss_reads_exact_proof_then_releases_postcommit(self):
        self.db.fail_ack = True
        recovery.recover_participating_executions()
        self.assertEqual("interrupted", self.db.run["status"])
        self.assertEqual(1, len(self.db.events))
        self.assertTrue(self.db.permit["released_at"])
        self.assertFalse(self.db.released_in_transaction)

    def test_disposition_commit_before_release_survives_terminal_run_and_retries_purely(self):
        with patch.object(permits, "release", return_value=False):
            recovery.recover_participating_executions()
        self.assertEqual("interrupted", self.db.run["status"])
        self.assertIsNone(self.db.permit["released_at"])
        recovery.recover_participating_executions()
        self.assertEqual(1, len(self.db.events))
        self.assertTrue(self.db.permit["released_at"])

    def test_exact_permit_lock_precedes_run_locks_without_admission(self):
        recovery.recover_participating_executions()
        locks = [sql for sql, _ in self.db.queries if "FOR UPDATE" in sql]
        self.assertIn("operation_execution_permits", locks[0])
        self.assertIn("SKIP LOCKED", locks[0])
        self.assertFalse(any("advisory" in sql for sql, _ in self.db.queries))

    def test_captured_managed_recovery_keeps_target_lock_and_one_fact_after_ready_domain_drift(self):
        self.db.run["data"] = {"bulk_target_round_id": 55}
        with patch.object(bulk_schema, "_READY_KEY", "different-domain"), \
             patch.object(bulk, "record_managed_change") as changed:
            recovery.recover_participating_executions()
            recovery.recover_participating_executions()
        target_queries = [index for index, (sql, _) in enumerate(self.db.queries)
                          if "operation_batch_run_links" in sql and "FOR UPDATE OF target" in sql]
        self.assertEqual(1, len(target_queries), "persisted original target lock must survive ready-key drift")
        task_queries = [index for index, (sql, _) in enumerate(self.db.queries)
                        if "operation_tasks" in sql and "FOR UPDATE" in sql]
        self.assertLess(target_queries[0], task_queries[0])
        changed.assert_called_once_with(self.db, 55, event_kind="recovered")

    def test_unmanaged_recovery_locks_run_before_task_like_cancel_and_finish(self):
        recovery.recover_participating_executions()
        locks = [sql for sql, _ in self.db.queries if "FOR UPDATE" in sql]
        run_index = next(index for index, sql in enumerate(locks) if "operation_runs" in sql)
        task_index = next(index for index, sql in enumerate(locks) if "operation_tasks" in sql)
        self.assertLess(run_index, task_index, "unmanaged recovery must not invert Run -> Task writers")

    def test_receipt_with_pending_cleanup_does_not_reclassify_or_release(self):
        self.db.receipt = {"id": 45}
        with patch.object(permits, "release", return_value=False):
            result = recovery.recover_participating_executions()
        self.assertEqual(0, result["recovered"])
        self.assertEqual("running", self.db.run["status"])
        self.assertIsNone(self.db.disposition)
        self.assertIsNone(self.db.permit["released_at"])

    def test_wrong_ticket_domain_never_mutates_original_run(self):
        self.db.permit["metadata"]["settlement_ticket"]["domain_id"] = "other-domain"
        result = recovery.recover_participating_executions()
        self.assertEqual(0, result["recovered"])
        self.assertEqual("running", self.db.run["status"])
        self.assertIsNone(self.db.disposition)

    def test_keyset_scan_wraps_to_revisit_pending_permits(self):
        with patch.object(permits, "release", return_value=False):
            recovery.recover_participating_executions()
        self.assertIsNone(self.db.permit["released_at"])
        recovery.recover_participating_executions()
        self.assertTrue(self.db.permit["released_at"])
        self.assertEqual(1, len(self.db.events))
        self.assertTrue(any(
            sql.startswith("SELECT") and "operation_execution_permits" in sql
            and "ORDER BY permit_id" in sql and "AND permit_id >" not in sql
            for sql, _ in self.db.queries))

    def test_recovery_removes_only_the_original_expired_lease_token(self):
        self.db.leases = [{"lease_token": "original-expired", "valid": False}]
        recovery.recover_participating_executions()
        deleted = [(sql, params) for sql, params in self.db.queries
                   if sql.startswith("DELETE") and "account_operation_leases" in sql]
        self.assertEqual(1, len(deleted))
        self.assertEqual((7, "original-expired"), deleted[0][1])
        self.assertIn("expires_at <= now()", deleted[0][0])

    def test_missing_process_start_is_not_positive_exit_proof(self):
        owner = {"host_id": "same-host", "pid": 99}
        self.assertFalse(recovery._original_process_exited(owner))

    def test_rejected_remote_write_is_interrupted_without_fabricated_unknown(self):
        result = values.classify_lost_receipt({"data": {"remote_intent": {
            "kind": "remote_write", "state": "rejected"}}})
        self.assertEqual("interrupted", result["status"])
        self.assertEqual("interrupted", result["result_summary"]["outcome"])

    def test_remote_write_without_rejection_classifies_attention_unknown(self):
        result = values.classify_lost_receipt({"data": {"remote_intent": {
            "kind": "remote_write", "receipt_state": "started", "action": "password_submit"}}})
        self.assertEqual("attention_required", result["status"])
        self.assertEqual("request_unknown", result["result_summary"]["outcome"])
        self.assertTrue(result["result_summary"]["reconcile_required"])

    def test_recovery_keeps_permit_when_resource_is_unproved(self):
        self.assertEqual("cleanup_pending", recovery._recovery_resource_disposition(
            [{"state": "reconciliation_required"}]))

    def test_recovery_marks_no_blocking_resources_only_for_empty_rows(self):
        self.assertEqual("no_blocking_resources", recovery._recovery_resource_disposition([]))

    def test_owner_exit_requires_process_identity_and_ignores_thread(self):
        owner = {"host_id": "host-a", "pid": 99, "process_start": "start-a", "thread_id": 7}
        with patch("core.storage.operations.permits.owner_liveness", return_value="exited") as probe:
            self.assertTrue(recovery._original_process_exited(owner))
        probe.assert_called_once_with({"host_id": "host-a", "pid": 99, "process_start": "start-a"})
