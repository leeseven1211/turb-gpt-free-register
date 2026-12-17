"""真实隔离 PostgreSQL 的同名许可表重建契约。"""
from tests.support_pg import PostgresTestCase
from tests.storage_support import permit_readiness_postgres as facts


class PermitReadinessPostgresTests(PostgresTestCase):
    def test_explicit_operation_reset_rebuilds_same_named_permit_tables(self):
        self.assertEqual(([True, True, True, True], 1), facts.rebuild_same_domain())
