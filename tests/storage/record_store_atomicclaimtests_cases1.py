"""AtomicClaimTests 的分组测试；原测试类保留收集身份和生命周期。"""

import threading
from tests.storage_support import record_store_row_facts2


class AtomicClaimTestsCases1:
    def test_second_claim_is_rejected(self):
        self.assertTrue(self._claim())
        self.assertFalse(self._claim())

    def test_only_one_of_many_concurrent_claims_wins(self):
        """这正是旧实现做不到的：threading.RLock 挡不住另一个进程。"""
        results = []
        lock = threading.Lock()

        def attempt():
            ok = self._claim()
            with lock:
                results.append(ok)

        threads = [threading.Thread(target=attempt) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(sum(1 for r in results if r), 1, f"应恰好一个成功，实际 {results}")

    def test_claim_is_released_when_status_cleared(self):
        self.assertTrue(self._claim())
        record_store_row_facts2.claim_is_released_when_status_cleared_patch_row_44(
            self.acc_id, {"live_check_status": "success"}
        )
        self.assertTrue(self._claim())

    def test_deactivated_account_cannot_be_claimed(self):
        record_store_row_facts2.deactivated_account_cannot_be_claimed_patch_row_45(
            self.acc_id, {"account_status": "deactivated"}
        )
        self.assertFalse(self._claim())
