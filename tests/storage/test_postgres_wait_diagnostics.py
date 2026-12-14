"""在隔离 schema 内验证真实 PostgreSQL 锁超时的诊断。"""

from psycopg.errors import LockNotAvailable

from tests.storage_support import storage_lock_probes as probes
from tests.support_pg import PostgresTestCase
from tests.storage_support import postgres_wait_diagnostics_database_facts1


class PostgresWaitDiagnosticsTests(PostgresTestCase):
    def test_lock_timeout_preserves_driver_error_and_hides_statement(self):
        with probes.wait_relation_owner():
            with self.assertLogs("core.postgres_store", level="WARNING") as captured:
                with self.assertRaises(LockNotAvailable):
                    postgres_wait_diagnostics_database_facts1.lock_timeout_preserves_driver_error_and_hides_statement_facts_2()

        message = next(row.getMessage() for row in captured.records if "code=db_lock_unavailable" in row.getMessage())
        self.assertIn("sqlstate=55P03", message)
        self.assertRegex(message, r"\btransaction_ms=\d+\.\d")
        self.assertNotIn("test_private_wait_relation", message)
        self.assertNotIn("SELECT", message)
        observed_1 = (
            postgres_wait_diagnostics_database_facts1.lock_timeout_preserves_driver_error_and_hides_statement_facts_1()
        )
        self.assertEqual(observed_1, (1,))
