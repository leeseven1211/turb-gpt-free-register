"""数组绑定与原集合成员判断保持相同的 PostgreSQL 语义。"""
from tests.storage_support.array_predicate_facts import membership_results
from tests.support_pg import PostgresTestCase


class ArrayPredicateSemanticsTests(PostgresTestCase):
    def test_empty_null_duplicates_and_bigint_membership(self):
        self.assertEqual(membership_results(), [True, False, None, True, None])
