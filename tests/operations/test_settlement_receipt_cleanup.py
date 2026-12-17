"""真实 PostgreSQL 核对原回执正常清理的批量原子完成与安全回退。"""
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
from types import SimpleNamespace
from unittest.mock import patch

from core.operations import task_gateway
from core.accounts.operation_routes import own_account_route
from core.operations.settlement_contracts import seal_intent
from core.storage.operations import settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import record_fixtures
from tests.storage_support.settlement_receipt_cleanup import (
    alter_job, measure_cleanup, read_facts, replace_current_run, rollback_after_dependency, seed_handoff,
)


class ReceiptCleanupTests(RecoveryPostgresFixture):
    def setUp(self):
        super().setUp()
        account = record_fixtures.seed_accounts([{"email": "receipt-cleanup@example.test"}])[0]
        task = store.create_runtime_task(task_type="plan_check", account_id=account,
                                        email="receipt-cleanup@example.test",
                                        resource_family="receipt-cleanup", trigger="test")
        self.ticket = self._admit_account_task(task)["settlement_ticket"]
        self.resource = store.register_resource(
            self.ticket["run_id"], resource_type="proxy_lease", provider="synthetic", external_id="receipt-route",
            detail={"execution_id": self.ticket["execution_id"], "actor_scope": "owner_process"},
        )
        payload = {"resource_id": self.resource["id"], "resource_uuid": self.resource["resource_uuid"],
                   "external_id": self.resource["external_id"], "run_id": self.ticket["run_id"],
                   "execution_id": self.ticket["execution_id"]}
        intent = seal_intent(kind="terminal", origin={**self.ticket, "lease_requirement": "not_acquired"},
                             payload={"status": "success", "log_file": "receipt-fastpath.log"},
                             obligations=[{"action_kind": "resource_release", "resource_identity":
                                           f"operation-resource:{self.resource['resource_uuid']}",
                                           "blocks_permit": True, "payload": payload}])
        store.register_task_dependency(parent_source_system="test", parent_source_id="parent",
                                       child_source_system="native_operations",
                                       child_source_id=str(self.ticket["task_id"]), dependency_type="test")
        settlements.submit_intent(intent, domain=self.domain)
        # 历史回执及显式 blocking 义务继续覆盖原有快清理契约。
        alter_job(self.ticket, "dependency_ready", {"blocks_permit": True})

    def run_fast(self):
        return settlements.cleanup_receipt_blocking(
            self.ticket, domain=self.domain, deadline=monotonic() + 3,
        )

    def prepare_ready(self):
        self.assertTrue(store.release_resource(self.resource["id"]))
        seed_handoff(self.ticket)

    def test_one_commit_completes_blockers_and_notifies_only_after_commit(self):
        self.prepare_ready()
        observed = []
        with patch.object(task_gateway, "notify_dependency_ready",
                          side_effect=lambda value: observed.append(read_facts(self.ticket))):
            result, commits = measure_cleanup(self.ticket, self.domain)
        self.assertEqual({"state": "done", "completed_jobs": 2}, result)
        self.assertEqual(1, commits)
        self.assertEqual(1, len(observed))
        self.assertEqual(["ready"], observed[0]["dependencies"])
        jobs = {row["action_kind"]: row for row in observed[0]["jobs"]}
        for kind in ("resource_release", "dependency_ready"):
            self.assertEqual("done", jobs[kind]["state"])
            self.assertEqual(1, jobs[kind]["attempts"])
            self.assertIsNone(jobs[kind]["claim_token"])
        self.assertEqual("pending", jobs["run_log"]["state"])
        self.assertFalse(settlements.cleanup_blocks_permit(
            self.ticket["permit_id"], self.ticket["execution_id"], domain=self.domain))
        self.assertEqual({"state": "done", "completed_jobs": 0}, self.run_fast())

    def test_missing_handoff_and_unconfirmed_resource_leave_jobs_unchanged(self):
        before = read_facts(self.ticket)
        self.assertIsNone(self.run_fast())
        self.assertEqual(before, read_facts(self.ticket))
        seed_handoff(self.ticket)
        self.assertIsNone(self.run_fast())
        self.assertEqual(before, read_facts(self.ticket))

    def test_retry_failure_or_unknown_blocking_job_uses_original_path(self):
        self.prepare_ready()
        for changes in ({"attempts": 1}, {"last_error_code": "storage_unavailable"},
                        {"action_kind": "completion_dependency"}):
            with self.subTest(changes=changes):
                alter_job(self.ticket, "resource_release", changes)
                before = read_facts(self.ticket)
                self.assertIsNone(self.run_fast())
                self.assertEqual(before, read_facts(self.ticket))
                kind = changes.get("action_kind", "resource_release")
                alter_job(self.ticket, kind, {"attempts": 0, "last_error_code": None,
                                               "action_kind": "resource_release"})

    def test_failed_batch_rolls_back_claims_and_dependency_update(self):
        self.prepare_ready()
        before = read_facts(self.ticket)
        with rollback_after_dependency(), patch.object(task_gateway, "notify_dependency_ready") as notify:
            self.assertIsNone(self.run_fast())
            notify.assert_not_called()
        self.assertEqual(before, read_facts(self.ticket))
        self.assertEqual("done", self.run_fast()["state"])

    def test_two_connections_cannot_complete_the_same_job_twice(self):
        self.prepare_ready()
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: self.run_fast(), range(2)))
        self.assertTrue(any(result and result["completed_jobs"] == 2 for result in results))
        facts = read_facts(self.ticket)
        self.assertTrue(all(row["attempts"] == 1 for row in facts["jobs"] if row["action_kind"] != "run_log"))
        self.assertEqual(["ready"], facts["dependencies"])

    def test_newer_task_generation_supersedes_old_dependency_only(self):
        self.prepare_ready()
        replace_current_run(self.ticket)
        self.assertEqual("done", self.run_fast()["state"])
        facts = read_facts(self.ticket)
        jobs = {row["action_kind"]: row["state"] for row in facts["jobs"]}
        self.assertEqual("done", jobs["resource_release"])
        self.assertEqual("superseded", jobs["dependency_ready"])
        self.assertEqual(["waiting"], facts["dependencies"])


class ReceiptCleanupCoordinatorTests(SettlementClaimReadinessCase):
    def test_real_coordinator_releases_confirmed_insert_without_cleanup_and_scans_log(self):
        actual = settlements.cleanup_receipt_blocking
        results = []

        def observe(*args, **kwargs):
            value = actual(*args, **kwargs)
            results.append(value)
            return value

        admitted = task_gateway.admit_operation_run(self.create_run(0))
        self.assertTrue(admitted)
        execution = admitted.context

        def callback():
            context = task_gateway.OperationHandlerContext(execution.claimed_run,
                                                          execution_id=execution.execution_id)
            context.acquire_lease(scope_kind="final")
            route = SimpleNamespace(provider="synthetic", lease=None, release=lambda **kwargs: True)
            own_account_route(context, route, purpose="test", actor_scope="owner_process").release()
            return context.finish(status="success")

        with patch.object(settlements, "cleanup_receipt_blocking", observe):
            self.assertEqual("success", task_gateway.execute_admitted(execution, callback)["status"])
            self.fixture.wait_for_execution_released(execution)
        self.assertEqual([], results)
        self.fixture.close()
        facts = read_facts(execution.settlement_ticket)
        self.assertTrue(all(row["state"] == "done" for row in facts["jobs"]))
