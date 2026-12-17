"""只有新 terminal 内置依赖通知异步；显式和历史 blocking 义务保持原值。"""
from time import monotonic

from core.operations.settlement_contracts import seal_intent
from core.storage.operations import permits, settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import record_fixtures
from tests.storage_support.settlement_receipt_cleanup import alter_job, read_facts, seed_handoff


class BuiltinDependencyTests(RecoveryPostgresFixture):
    def setUp(self):
        super().setUp()
        account = record_fixtures.seed_accounts([{"email": "builtin-dependency@example.test"}])[0]
        task = store.create_runtime_task(task_type="plan_check", account_id=account,
                                        email="builtin-dependency@example.test", resource_family="builtin-dependency")
        self.ticket = self._admit_account_task(task)["settlement_ticket"]

    def dependency(self, name):
        return store.register_task_dependency(
            parent_source_system="test", parent_source_id=name, child_source_system="native_operations",
            child_source_id=str(self.ticket["task_id"]), dependency_type="builtin-test")

    def submit(self, obligations=()):
        intent = seal_intent(kind="terminal", origin={**self.ticket, "lease_requirement": "not_acquired"},
                             payload={"status": "success"}, obligations=obligations)
        settlements.submit_intent(intent, domain=self.domain)
        return intent

    def jobs(self):
        return [row for row in read_facts(self.ticket)["jobs"] if row["action_kind"] == "dependency_ready"]

    def drain(self):
        seed_handoff(self.ticket)
        for _ in range(5):
            result = settlements.run_cleanup_once(domain=self.domain, permit_id=self.ticket["permit_id"],
                                                  execution_id=self.ticket["execution_id"], deadline=monotonic() + 3)
            if result is None:
                break
            self.assertIn(result["state"], {"done", "superseded"})

    def test_new_builtin_releases_permit_while_notification_stays_durable_and_later_delivers(self):
        self.dependency("waiting-parent")
        self.submit()
        job, = self.jobs()
        self.assertFalse(job["blocks_permit"])
        self.assertEqual("pending", job["state"])
        self.assertEqual(["waiting"], read_facts(self.ticket)["dependencies"])
        self.assertTrue(permits.release(self.ticket["permit_id"], self.ticket["execution_id"]))
        self.assertFalse(permits.validate(self.ticket["permit_id"], self.ticket["execution_id"]))
        self.assertEqual("pending", self.jobs()[0]["state"])
        self.drain()
        self.assertEqual(["ready"], read_facts(self.ticket)["dependencies"])
        self.assertEqual("done", self.jobs()[0]["state"])

    def test_late_dependency_reads_terminal_child_before_notification_is_delivered(self):
        self.submit()
        self.assertFalse(self.jobs()[0]["blocks_permit"])
        self.assertTrue(permits.release(self.ticket["permit_id"], self.ticket["execution_id"]))
        self.assertEqual("ready", self.dependency("late-parent")["status"])
        self.assertEqual("pending", self.jobs()[0]["state"])
        self.drain()
        self.assertEqual(["ready"], read_facts(self.ticket)["dependencies"])

    def test_explicit_same_key_blocking_job_wins_over_builtin_and_retains_capacity(self):
        payload = {"origin_task_id": self.ticket["task_id"], "origin_run_id": self.ticket["run_id"],
                   "origin_run_uuid": self.ticket["run_uuid"], "origin_execution_id": self.ticket["execution_id"],
                   "child_source_system": "native_operations", "child_source_id": str(self.ticket["task_id"]),
                   "child_status": "success", "child_result": {"custom": True}}
        self.submit([{"action_kind": "dependency_ready", "resource_identity": self.ticket["run_uuid"],
                      "blocks_permit": True, "payload": payload}])
        job, = self.jobs()
        self.assertTrue(job["blocks_permit"])
        self.assertFalse(permits.release(self.ticket["permit_id"], self.ticket["execution_id"]))
        self.drain()
        self.assertTrue(permits.release(self.ticket["permit_id"], self.ticket["execution_id"]))

    def test_existing_historical_blocking_job_is_not_rewritten_on_receipt_replay(self):
        intent = self.submit()
        alter_job(self.ticket, "dependency_ready", {"blocks_permit": True})
        settlements.submit_intent(intent, domain=self.domain)
        self.assertTrue(self.jobs()[0]["blocks_permit"])
        self.assertFalse(permits.release(self.ticket["permit_id"], self.ticket["execution_id"]))
        self.drain()
        self.assertTrue(permits.release(self.ticket["permit_id"], self.ticket["execution_id"]))
