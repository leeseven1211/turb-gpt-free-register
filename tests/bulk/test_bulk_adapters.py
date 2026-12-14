"""批量领域契约：只在隔离schema写入队列，不执行外部服务。"""
from unittest import TestCase

from tests.support_pg import PostgresTestCase


from tests.bulk.bulk_adapter_result_cases import BulkResultTestsPart1

class BulkResultTests(BulkResultTestsPart1, TestCase):
    pass


from tests.bulk.bulk_adapter_submission_cases import BulkAdapterStoreTestsPart1

class BulkAdapterStoreTests(BulkAdapterStoreTestsPart1, PostgresTestCase):
    pass


from tests.bulk.bulk_adapter_managed_cases import ManagedAdapterTestsPart1

class ManagedAdapterTests(ManagedAdapterTestsPart1, BulkAdapterStoreTests):
    pass
