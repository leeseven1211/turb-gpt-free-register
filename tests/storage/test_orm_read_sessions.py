"""已有 autocommit 读取继续受映射和只读约束保护。"""
from tests.storage_support.orm_read_sessions import assert_autocommit_read_and_rejections
from tests.support_pg import PostgresTestCase


class OrmReadSessionTests(PostgresTestCase):
    def test_autocommit_reads_do_not_open_physical_transaction_or_accept_writes(self):
        assert_autocommit_read_and_rejections(self)
