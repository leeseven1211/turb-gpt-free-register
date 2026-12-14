# -*- coding: utf-8 -*-
"""record_store 行级存储的行为测试。

重点验证三件旧 blob 方案做不到的事：
  1. 部分更新只动指定字段，并发改不同字段不会互相覆盖
  2. 条件更新实现真正的抢占（跨连接，不依赖进程内锁）
  3. 跨表事务能整体回滚
"""

import unittest

from core.storage import records as rs
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_store_row_facts1
from tests.storage_support import record_store_row_facts2
from tests.storage.record_store_recordstoreschematests_cases1 import RecordStoreSchemaTestsCases1
from tests.storage.record_store_recordstoremigrationtests_cases1 import RecordStoreMigrationTestsCases1
from tests.storage.record_store_recordstoremigrationtests_cases2 import RecordStoreMigrationTestsCases2
from tests.storage.record_store_partialupdatetests_cases1 import PartialUpdateTestsCases1
from tests.storage.record_store_atomicclaimtests_cases1 import AtomicClaimTestsCases1
from tests.storage.record_store_crosstabletransactiontests_cases1 import CrossTableTransactionTestsCases1
from tests.storage.record_store_querytests_cases1 import QueryTestsCases1
from tests.storage.record_store_identitysequencetests_cases1 import IdentitySequenceTestsCases1


class RecordStoreSchemaTests(RecordStoreSchemaTestsCases1, PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        record_store_row_facts1.setUp_init_1()


class RecordStoreMigrationTests(RecordStoreMigrationTestsCases1, RecordStoreMigrationTestsCases2, PostgresTestCase):
    pass


class PartialUpdateTests(PartialUpdateTestsCases1, PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        record_store_row_facts1.setUp_init_29()
        self.acc_id = record_store_row_facts1.setUp_insert_row_30(
            {"email": "merge@example.test", "access_token": "token-original", "note": "原备注"}
        )


class AtomicClaimTests(AtomicClaimTestsCases1, PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        record_store_row_facts2.setUp_init_41()
        self.acc_id = record_store_row_facts2.setUp_insert_row_42({"email": "claim@example.test"})

    def _claim(self) -> bool:
        return record_store_row_facts2._claim_claim_row_43(
            self.acc_id, {"live_check_status": "queued", "live_check_trigger": "manual"}
        )


class CrossTableTransactionTests(CrossTableTransactionTestsCases1, PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        record_store_row_facts2.setUp_init_46()


class QueryTests(QueryTestsCases1, PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        record_store_row_facts2.setUp_init_51()
        for i, (email, archived, plan) in enumerate(
            [
                ("q1@example.test", False, "plus"),
                ("q2@example.test", False, "free"),
                ("q3@example.test", True, "free"),
            ],
            start=1,
        ):
            record_store_row_facts2.setUp_insert_row_52(
                {"email": email, "archived": archived, "current_plan_type": plan}
            )


class IdentitySequenceTests(IdentitySequenceTestsCases1, PostgresTestCase):
    pass


if __name__ == "__main__":
    unittest.main()
