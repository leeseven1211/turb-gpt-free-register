"""等待原因的展示写入不占准入锁，也不能改写真实竞争请求。"""
from concurrent.futures import ThreadPoolExecutor

from core.storage.operations import permits
from tests.support_pg import PostgresTestCase
from tests.storage_support.waiting_observation_lock import WaitingObservationScenario


class WaitingObservationLockTests(PostgresTestCase):
    def setUp(self):
        self.scenario = WaitingObservationScenario()

    def test_observation_finishes_while_another_transaction_holds_admission(self):
        with ThreadPoolExecutor(max_workers=1) as pool:
            with self.scenario.admission_held():
                future = pool.submit(self.scenario.observe, ["free-observation"])
                self.assertEqual([{"blocked_by": ["executor_capacity"]}], future.result(timeout=1))

    def test_actual_request_identity_and_fairness_survive_concurrent_observer(self):
        before_cursor = permits.dispatch_cursor()
        original, after = self.scenario.observe_actual_request_race("actual-request")
        self.assertEqual(original, after)
        self.assertEqual(before_cursor, permits.dispatch_cursor())
        self.assertFalse(after["observed_only"])
        self.assertEqual(["account_busy"], after["blocked_by"])

    def test_two_observers_with_reverse_input_complete_without_deadlock(self):
        self.assertEqual([True, True], self.scenario.parallel_reverse_observers())

    def test_result_order_stays_the_same_as_input_order(self):
        keys = ["order-z", "order-a", "order-m"]
        result = self.scenario.observe(keys, distinct_reasons=True)
        self.assertEqual([{"blocked_by": [key]} for key in keys], result)

    def test_mixed_clear_and_upsert_share_one_ascending_lock_order(self):
        self.assertEqual([True, True], self.scenario.parallel_mixed_writes())

    def test_bulk_order_uses_same_fixed_collation_as_segment_boundaries(self):
        self.assertTrue(self.scenario.check_special_key_order())
