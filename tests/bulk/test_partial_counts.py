"""历史部分成功计数的真实 PostgreSQL 读取与固定 SQL 次数契约。"""

from unittest import TestCase


from tests.support_pg import PostgresTestCase


from tests.bulk.partial_counts_single_distinct_scope_cases_1 import PartialCountsSqlTestsPart1

class PartialCountsSqlTests(PartialCountsSqlTestsPart1, TestCase):
    pass


from tests.bulk.partial_counts_modern_list_keeps_cases_2 import PartialCountsTestsPart1
from tests.bulk.partial_counts_missing_newer_snapshot_cases_2 import PartialCountsTestsPart2

class PartialCountsTests(PartialCountsTestsPart1, PartialCountsTestsPart2, PostgresTestCase):
    pass
