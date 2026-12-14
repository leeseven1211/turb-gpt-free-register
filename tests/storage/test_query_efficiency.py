# -*- coding: utf-8 -*-
"""查询效率回归。

拆表后读路径的成本结构变了：以前整个集合是一行 blob（还带 1 秒缓存），
现在是多行多次查询。于是两类问题会悄悄冒出来——
  1. 为了取一条记录而加载整张表，在逐条调用的地方退化成 N+1
  2. 每次查询新建数据库连接（实测建连接 38ms、真正查询 2.4ms）

这两点都不会让测试变红，只会让页面变慢，所以用查询计数把它们钉住。
"""

import unittest
import uuid

from core import db
from core.storage import records as rs
from core.registration import service as svc
from tests.support_pg import PostgresTestCase
from tests.storage_support import query_efficiency_row_facts1


from tests.storage_support.storage_query_capture import QueryCounter as _QueryCounter
from tests.storage_support.storage_pool_probe import PoolReuseProbe


class SingleRowLookupTests(PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        query_efficiency_row_facts1.setUp_init_1()
        self.ids = [query_efficiency_row_facts1.setUp_insert_row_2({"email": f"q{i}@example.test"}) for i in range(40)]

    def test_get_account_does_not_scan_the_table(self):
        with _QueryCounter() as c:
            db.get_account(self.ids[7])
        self.assertLessEqual(c.count, 2, "取一条账号不该扫全表")

    def test_get_account_by_email_does_not_scan_the_table(self):
        with _QueryCounter() as c:
            db.get_account_by_email("q7@example.test")
        self.assertLessEqual(c.count, 2)

    def test_count_accounts_is_a_single_aggregate(self):
        with _QueryCounter() as c:
            self.assertEqual(db.count_accounts(), 40)
        self.assertLessEqual(c.count, 2)


class RetryInfoFanoutTests(PostgresTestCase):
    """get_retry_info 会被列表页对每一条任务调用一次。

    它内部的两次查找（同链成功任务、关联账号）一旦退化成全表扫描，
    100 条任务的列表就会慢到以秒计——这正是切换后真实遇到的问题。
    """

    def setUp(self):
        rs.reset_ready()
        query_efficiency_row_facts1.setUp_init_3()
        for i in range(60):
            query_efficiency_row_facts1.setUp_insert_row_4(
                {"job_uuid": f"u{i}", "status": "failed", "email": f"j{i}@example.test", "root_job_id": i}
            )
        for i in range(60):
            query_efficiency_row_facts1.setUp_insert_row_5({"email": f"j{i}@example.test"})

    def test_per_job_cost_does_not_grow_with_table_size(self):
        job = db.list_jobs(limit=1)[0]
        with _QueryCounter() as c:
            svc.get_retry_info(job)
        self.assertLessEqual(c.count, 6, f"单条任务用了 {c.count} 次查询，疑似退化成全表扫描")

    def test_successful_retry_lookup_is_pushed_into_sql(self):
        job = db.list_jobs(limit=1)[0]
        with _QueryCounter() as c:
            db.get_successful_retry_for_job(int(job["id"]))
        self.assertLessEqual(c.count, 3)


class ConnectionPoolTests(PostgresTestCase):
    def test_connections_are_pooled_not_reopened(self):
        """连接是借出来的，不是每次新建的。

        建连接约 38ms、查询约 2.4ms；不池化的话，列表页每渲染一行都要重新握手。
        """
        # A process-wide pool may already contain >= 8 live connections after
        # earlier concurrency tests. FIFO circulation is reuse, even if the
        # first eight borrowed Python objects are all different.
        kwargs = {"application_name": "test_pool_reuse_" + uuid.uuid4().hex}
        pool = PoolReuseProbe(kwargs["application_name"])
        self.addCleanup(pool.close)
        width = pool.width
        warm_pids = pool.warm_all()
        self.assertEqual(len(warm_pids), width)
        before = pool.statistics()
        self.assertEqual(before["pool_available"], width)
        self.assertEqual(before["pool_size"], width)
        seen_pids = set()
        for _ in range(width * 2 + 1):
            identity, closed = pool.borrow_state()
            seen_pids.add(identity)
            self.assertFalse(closed, "归还连接不应关闭真实数据库连接")
        after = pool.statistics()
        self.assertEqual(seen_pids, warm_pids, "借还必须复用预热的数据库会话")
        self.assertEqual(
            after.get("connections_num", 0), before.get("connections_num", 0), "预热后的借还不应触发新数据库握手"
        )
        self.assertEqual(after["pool_available"], width, "所有借出的连接必须归还")
        self.assertEqual(after.get("requests_waiting", 0), 0)


if __name__ == "__main__":
    unittest.main()
