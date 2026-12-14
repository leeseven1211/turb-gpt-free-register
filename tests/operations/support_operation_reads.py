"""任务读取回归的历史schema装配与旧查询对照入口。"""
from unittest.mock import patch
from core import account_task_store, operation_task_store
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_read_datasets as read_facts


class OperationReadFixture(PostgresTestCase):
    def setUp(self):
        self.schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.schema_patch.start()
        account_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()


    def tearDown(self):
        self.schema_patch.stop()


    def _reference_list(self, filters):
        return read_facts.reference_list(filters)
