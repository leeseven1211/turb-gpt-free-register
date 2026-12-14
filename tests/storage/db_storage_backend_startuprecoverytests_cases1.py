"""StartupRecoveryTests 的分组测试；原测试类保留收集身份和生命周期。"""

from core import db
from tests.storage_support import db_storage_backend_scenario
from tests.storage_support import db_storage_backend_row_facts1
from tests.storage_support import db_storage_backend_database_facts1


class StartupRecoveryTestsCases1:
    def test_recovery_preserves_every_row(self):
        before_jobs = db_storage_backend_row_facts1.recovery_preserves_every_row_count_rows_20()
        before_accounts = db_storage_backend_row_facts1.recovery_preserves_every_row_count_rows_21()

        db.recover_interrupted_registration_jobs()
        db.recover_interrupted_plan_checks()
        db.recover_interrupted_live_checks()

        self.assertEqual(db_storage_backend_row_facts1.recovery_preserves_every_row_count_rows_22(), before_jobs)
        self.assertEqual(db_storage_backend_row_facts1.recovery_preserves_every_row_count_rows_23(), before_accounts)

    def test_repeated_recovery_is_stable(self):
        """模拟连续重启：行数必须始终不变。"""
        for _ in range(3):
            db.recover_interrupted_registration_jobs()
            self.assertEqual(
                db_storage_backend_row_facts1.repeated_recovery_is_stable_count_rows_24(), len(self.job_ids)
            )
            self.assertEqual(
                db_storage_backend_row_facts1.repeated_recovery_is_stable_count_rows_25(), len(self.acc_ids)
            )

    def test_recovery_only_rewrites_interrupted_rows(self):
        """已完成的任务不该被恢复流程重写。"""
        before = db_storage_backend_database_facts1.recovery_only_rewrites_interrupted_rows_facts_2()

        db.recover_interrupted_registration_jobs()

        after = db_storage_backend_scenario.recovery_only_rewrites_interrupted_rows_database_4()

        rewritten = {i for i in after if before.get(i) != after[i]}
        finished = {self.job_ids[0], self.job_ids[1], self.job_ids[4]}
        self.assertFalse(rewritten & finished, f"已完成的任务被重写了: {sorted(rewritten & finished)}")
