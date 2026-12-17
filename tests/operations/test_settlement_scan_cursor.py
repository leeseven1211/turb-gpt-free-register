"""清理扫描仅越过已检查项，保持逐项执行、CAS和低位回绕。"""
from time import monotonic
from unittest.mock import patch

from core.storage.operations import settlement_cleanup_queue as queue, settlements
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import settlement_scan_cursor as support


class CleanupScanCursorTests(RecoveryPostgresFixture):
    def setUp(self):
        super().setUp()
        support.reset_cursor(self.domain)

    def once(self, **kwargs):
        return settlements.run_cleanup_once(domain=self.domain, deadline=monotonic() + 3, **kwargs)

    def test_thirty_three_jobs_complete_in_order_without_skipping_unchecked_page_members(self):
        self.assert_ordered(33)

    def test_sixty_five_jobs_complete_in_order_without_skipping_unchecked_page_members(self):
        self.assert_ordered(65)

    def assert_ordered(self, count):
        with support.jobs(self.domain, count) as rows:
            for row in rows:
                with support.observe_queries() as queries:
                    result = self.once()
                self.assertEqual({"cleanup_id": row["id"], "state": "done"}, result)
                self.assertEqual(row["id"], support.cursor(self.domain))
                self.assertEqual({"read": 2, "write": 2}, queries)
            self.assertIsNone(self.once())
            self.assertEqual(0, support.cursor(self.domain))
            self.assertTrue(all(row["state"] == "done" and row["attempts"] == 1
                and row["claim_token"] is None and row["completed_at"] for row in support.facts(self.domain)))

    def test_unready_low_page_does_not_starve_high_job_and_wrap_recovers_new_handoff(self):
        with support.jobs(self.domain, 33, unready=range(32)) as rows:
            self.assertIsNone(self.once())
            self.assertEqual(rows[31]["id"], support.cursor(self.domain))
            self.assertEqual(rows[32]["id"], self.once()["cleanup_id"])
            self.assertIsNone(self.once())
            self.assertEqual(0, support.cursor(self.domain))
            support.handoff(self.domain, rows[0])
            self.assertEqual(rows[0]["id"], self.once()["cleanup_id"])
            actual = support.facts(self.domain)
            self.assertEqual([rows[0]["id"], rows[32]["id"]], [row["id"] for row in actual if row["state"] == "done"])
            self.assertTrue(all(row["attempts"] == 0 for row in actual[1:32]))

    def test_cas_loser_checks_next_candidate_and_cursor_stops_at_actual_winner(self):
        with support.jobs(self.domain, 3) as rows, support.competing_claim(self.domain, rows[0]) as competed:
            with support.observe_queries() as queries:
                result = self.once()
            self.assertEqual([True], competed)
            self.assertEqual(rows[1]["id"], result["cleanup_id"])
            self.assertEqual(rows[1]["id"], support.cursor(self.domain))
            self.assertEqual({"read": 2, "write": 3}, queries)
            actual = support.facts(self.domain)
            self.assertEqual(["claimed", "done", "pending"], [row["state"] for row in actual])
            self.assertEqual([1, 1, 0], [row["attempts"] for row in actual])

    def test_exact_permit_claim_never_moves_domain_cursor(self):
        with support.jobs(self.domain, 2) as rows:
            support.set_cursor(self.domain, 123456)
            result = self.once(permit_id=rows[1]["permit_id"], execution_id=rows[1]["execution_id"])
            self.assertEqual(rows[1]["id"], result["cleanup_id"])
            self.assertEqual(123456, support.cursor(self.domain))

    def test_handoff_error_does_not_skip_current_unchecked_candidate(self):
        with support.jobs(self.domain, 3, unready=range(3)) as rows:
            with patch.object(queue, "_cleanup_handoff_ready", side_effect=[False, RuntimeError("模拟移交读取失败")]):
                with self.assertRaisesRegex(RuntimeError, "模拟移交读取失败"):
                    support.claim_once(self.domain)
            self.assertEqual(rows[0]["id"], support.cursor(self.domain))
            self.assertTrue(all(row["attempts"] == 0 for row in support.facts(self.domain)))

    def test_claim_transaction_failure_keeps_current_candidate_for_retry(self):
        with support.jobs(self.domain, 2, unready=(0,)) as rows:
            with support.failed_claim_commit():
                with self.assertRaisesRegex(RuntimeError, "模拟认领提交前断开"):
                    support.claim_once(self.domain)
            self.assertEqual(rows[0]["id"], support.cursor(self.domain))
            self.assertTrue(all(row["attempts"] == 0 for row in support.facts(self.domain)))
            self.assertEqual(rows[1]["id"], self.once()["cleanup_id"])
