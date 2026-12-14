"""ClaimConcurrencyTests 的分组测试；原测试类保留收集身份和生命周期。"""

import threading
from datetime import datetime, timedelta
from core import db
from tests.storage_support import db_storage_backend_row_facts1


class ClaimConcurrencyTestsCases1:
    def test_plan_check_claim_is_exclusive_across_threads(self):
        results, lock = [], threading.Lock()

        def attempt():
            ok = db.claim_account_plan_check(acc_id=self.acc_id)
            with lock:
                results.append(ok)

        threads = [threading.Thread(target=attempt) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(sum(1 for r in results if r), 1, f"应恰好一个成功: {results}")

    def test_live_check_claim_is_exclusive_across_threads(self):
        results, lock = [], threading.Lock()

        def attempt():
            ok = db.claim_account_live_check(self.acc_id)
            with lock:
                results.append(ok)

        threads = [threading.Thread(target=attempt) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(sum(1 for r in results if r), 1, f"应恰好一个成功: {results}")

    def test_stale_queue_entry_is_reclaimable(self):
        self.assertTrue(db.claim_account_plan_check(acc_id=self.acc_id))
        self.assertFalse(db.claim_account_plan_check(acc_id=self.acc_id))

        stale = (datetime.now() - timedelta(seconds=3600)).isoformat(timespec="seconds")
        db_storage_backend_row_facts1.stale_queue_entry_is_reclaimable_patch_row_8(
            self.acc_id, {"plan_check_queued_at": stale}
        )
        self.assertTrue(
            db.claim_account_plan_check(acc_id=self.acc_id), "排队已超时的记录必须能被重新领取，否则会永久卡住"
        )

    def test_unparseable_timestamp_does_not_wedge_the_account(self):
        """时间戳损坏时必须放行——否则一行脏数据会让账号永远无法再被领取。"""
        db_storage_backend_row_facts1.unparseable_timestamp_does_not_wedge_the_account_patch_row_9(
            self.acc_id, {"plan_check_status": "queued", "plan_check_queued_at": "不是时间"}
        )
        self.assertTrue(db.claim_account_plan_check(acc_id=self.acc_id))

    def test_deactivated_account_is_not_claimable_for_live_check(self):
        db_storage_backend_row_facts1.deactivated_account_is_not_claimable_for_live_check_patch_row_10(
            self.acc_id, {"account_status": "deactivated"}
        )
        self.assertFalse(db.claim_account_live_check(self.acc_id))

    def test_mark_running_requires_an_active_claim(self):
        self.assertFalse(db.mark_account_plan_check_running(self.acc_id))
        self.assertTrue(db.claim_account_plan_check(acc_id=self.acc_id))
        self.assertTrue(db.mark_account_plan_check_running(self.acc_id))
