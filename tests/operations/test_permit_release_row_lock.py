"""真实多连接验证归还原许可不等待公共准入，原行锁和容量边界仍有效。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic

from core.storage.operations import permits
from core.storage.operations import settlements, store
from core.operations.settlement_contracts import seal_intent
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import record_fixtures
from tests.storage_support import permit_release_rows as facts
from tests.storage_support.settlement_receipt_cleanup import alter_job
from tests.support_pg import PostgresTestCase


class PermitReleaseRowLockTests(PostgresTestCase):
    def setUp(self):
        facts.initialize()

    def test_admission_lock_does_not_block_exact_release(self):
        row = facts.seed_legacy()[0]
        with ThreadPoolExecutor(1) as pool:
            with facts.admission_lock():
                started = monotonic()
                future = pool.submit(permits.release, row["permit_id"], row["execution_id"],
                                     deadline=started + 1)
                self.assertTrue(future.result(timeout=1.5))
                self.assertLess(monotonic() - started, 1)
        self.assertEqual(0, facts.active_facts()["total"])

    def test_original_permit_share_blocks_release_but_other_permit_is_independent(self):
        original, other = facts.seed_legacy(2)
        entered = Event()

        def release():
            entered.set()
            return permits.release(original["permit_id"], original["execution_id"], deadline=monotonic() + 2)

        with ThreadPoolExecutor(1) as pool:
            with facts.permit_share(original["permit_id"]):
                future = pool.submit(release)
                self.assertTrue(entered.wait(1))
                self.assertTrue(permits.release(other["permit_id"], other["execution_id"], deadline=monotonic() + 1))
                self.assertFalse(future.done())
                self.assertEqual(1, facts.active_facts()["total"])
            self.assertTrue(future.result(timeout=1.5))

    def test_two_legacy_releases_change_capacity_once_and_wrong_execution_is_unchanged(self):
        row = facts.seed_legacy()[0]
        self.assertFalse(permits.release(row["permit_id"], "wrong-generation"))
        self.assertEqual(1, facts.active_facts()["total"])
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(
                lambda _: permits.release(row["permit_id"], row["execution_id"], deadline=monotonic() + 2), range(2)))
        self.assertEqual([False, True], sorted(results))
        self.assertEqual({"total": 0, "max_per_key": 0}, facts.active_facts())

    def test_uncommitted_release_never_creates_a_fifty_first_slot(self):
        rows = facts.seed_legacy(50)
        with ThreadPoolExecutor(1) as pool:
            for index in range(3):
                entered, resume = Event(), Event()
                future = pool.submit(facts.release_before_commit, rows[index], entered, resume)
                try:
                    self.assertTrue(entered.wait(2))
                    rejected = facts.admit_legacy(f"replacement:{index}")
                    self.assertFalse(rejected.get("permit_id"))
                    self.assertIn("global_capacity", rejected["blocked_by"])
                    self.assertEqual({"total": 50, "max_per_key": 1}, facts.active_facts())
                finally:
                    resume.set()
                self.assertTrue(future.result(timeout=2))
                admitted = facts.admit_legacy(f"replacement:{index}")
                self.assertTrue(admitted.get("permit_id"), admitted)
                self.assertEqual({"total": 50, "max_per_key": 1}, facts.active_facts())


class ParticipatingReleaseRowLockTests(RecoveryPostgresFixture):
    def test_pending_receipt_retains_capacity_then_two_exact_releases_ack_once(self):
        account = record_fixtures.seed_accounts([{"email": "release-row@example.test"}])[0]
        task = store.create_runtime_task(task_type="plan_check", account_id=account,
                                         email="release-row@example.test", resource_family="release-row")
        ticket = self._admit_account_task(task)["settlement_ticket"]
        intent = seal_intent(kind="terminal", origin={**ticket, "lease_requirement": "not_acquired"},
                             payload={"status": "success"})
        settlements.submit_intent(intent, domain=self.domain)
        # 该场景检查历史 blocking 作业，不能因新内置异步通知而丢掉归还门禁。
        alter_job(ticket, "dependency_ready", {"blocks_permit": True})
        self.assertFalse(permits.release(ticket["permit_id"], ticket["execution_id"]))
        self.assertEqual(1, facts.active_facts()["total"])
        for _ in range(8):
            result = settlements.run_cleanup_once(domain=self.domain, permit_id=ticket["permit_id"],
                                                  execution_id=ticket["execution_id"])
            if result is None:
                break
            self.assertIn(result["state"], {"done", "superseded"})
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: permits.release(
                ticket["permit_id"], ticket["execution_id"], deadline=monotonic() + 2), range(2)))
        self.assertEqual([True, True], results)
        self.assertEqual({"total": 0, "max_per_key": 0}, facts.active_facts())
