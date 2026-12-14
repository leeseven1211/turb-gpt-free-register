# -*- coding: utf-8 -*-
"""db.py 换到行级存储之后的行为回归。

覆盖三件改造前做不到、且直接对应过真实故障的事：
  1. insert_account 把账号与邮箱池写在同一个事务里
  2. 三个 claim_* 跨连接互斥，且超时能回收
  3. 单字段更新只写变化的那一行，不再重写整个集合
"""

import unittest

from core.storage import records as rs
from tests.support_pg import PostgresTestCase
from tests.storage_support import db_storage_backend_row_facts1
from tests.storage_support import db_storage_backend_transaction_facts1
from tests.storage.db_storage_backend_insertaccounttransactiontests_cases1 import InsertAccountTransactionTestsCases1
from tests.storage.db_storage_backend_claimconcurrencytests_cases1 import ClaimConcurrencyTestsCases1
from tests.storage.db_storage_backend_writescopetests_cases1 import WriteScopeTestsCases1
from tests.storage.db_storage_backend_jobstoragetests_cases1 import JobStorageTestsCases1
from tests.storage.db_storage_backend_startuprecoverytests_cases1 import StartupRecoveryTestsCases1
from tests.storage.db_storage_backend_totpsecrettests_cases1 import TotpSecretTestsCases1


class InsertAccountTransactionTests(InsertAccountTransactionTestsCases1, PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        db_storage_backend_row_facts1.setUp_init_1()


class ClaimConcurrencyTests(ClaimConcurrencyTestsCases1, PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        db_storage_backend_row_facts1.setUp_init_6()
        self.acc_id = db_storage_backend_row_facts1.setUp_insert_row_7({"email": "claim@example.test"})


class WriteScopeTests(WriteScopeTestsCases1, PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        db_storage_backend_row_facts1.setUp_init_11()
        self.ids = [
            db_storage_backend_row_facts1.setUp_insert_row_12({"email": f"scope{i}@example.test"}) for i in range(6)
        ]

    def _row_versions(self) -> dict[int, str]:
        """读每行的 xmin —— 最后写入该行的事务号。

        不用 updated_at 判断"哪些行被写过"：它是秒级精度，同一秒内的写入看不出
        差别。xmin 由 PostgreSQL 维护，行被物理重写才会变，是精确的度量。
        """
        return db_storage_backend_transaction_facts1._row_versions_facts_1()


class JobStorageTests(JobStorageTestsCases1, PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        db_storage_backend_row_facts1.setUp_init_16()


class StartupRecoveryTests(StartupRecoveryTestsCases1, PostgresTestCase):
    """启动恢复不得清空数据。

    这条对应一次真实事故：未完成的存储层代码被线上服务加载后，启动恢复读到一张
    空表，又把空快照当成全量写了回去，361 条注册任务只剩 5 条。恢复逻辑只允许
    改状态，绝不允许改变行数。
    """

    def setUp(self):
        rs.reset_ready()
        db_storage_backend_row_facts1.setUp_init_17()
        self.job_ids = [
            db_storage_backend_row_facts1.setUp_insert_row_18(
                {"job_uuid": f"u-{i}", "status": s, "email": f"j{i}@example.test"}
            )
            for i, s in enumerate(["success", "failed", "running", "queued", "success"])
        ]
        self.acc_ids = [
            db_storage_backend_row_facts1.setUp_insert_row_19({"email": f"keep{i}@example.test"}) for i in range(4)
        ]


class TotpSecretTests(TotpSecretTestsCases1, PostgresTestCase):
    """TOTP secret 必须同时落到账号和邮箱素材上。

    只写进一边的话，人工拿邮箱素材登录时会因为缺 2FA 密钥而进不去。
    """

    def setUp(self):
        rs.reset_ready()
        db_storage_backend_row_facts1.setUp_init_26()
        db_storage_backend_row_facts1.setUp_insert_row_27({"email": "totp@example.test"})
        db_storage_backend_row_facts1.setUp_insert_row_28({"email": "totp@example.test", "status": "used"})


if __name__ == "__main__":
    unittest.main()
