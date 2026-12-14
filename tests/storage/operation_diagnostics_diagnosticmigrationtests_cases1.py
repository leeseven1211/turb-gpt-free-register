from tests.storage_support import storage_regression_hooks as hooks

"""DiagnosticMigrationTests 的分组测试；原测试类保留收集身份和生命周期。"""

from unittest.mock import patch
from core.storage.operations import schema
from tests.storage_support import operation_diagnostics_scenario
from tests.storage_support import operation_diagnostics_database_facts1
from tests.storage_support import operation_diagnostics_transaction_facts1


class DiagnosticMigrationTestsCases1:
    def test_runtime_requires_explicit_v4_migration(self):
        with patch.object(schema, "_FORCE_SCHEMA_CHECK", False):
            with self.assertRaisesRegex(RuntimeError, "migrate_operation_diagnostics"):
                hooks.ensure_diagnostic_schema(self.domain_id)
        self.assertEqual(self.diagnostic_columns(), [])
        self.assertEqual(self.versions(), [4])

    def test_preview_verify_and_repeated_apply_preserve_old_data_and_version(self):
        from tools.migrations.migrate_operation_diagnostics import migrate

        self.assertFalse(migrate("preview")["ready"])
        self.assertFalse(migrate("verify")["ready"])
        self.assertEqual(self.versions(), [4])
        self.assertEqual(self.diagnostic_columns(), [])
        self.assertTrue(migrate("apply")["ready"])
        self.assertTrue(migrate("apply")["ready"])
        self.assertTrue(migrate("verify")["ready"])
        self.assertEqual(self.versions(), [4, 5])
        self.assertEqual(
            self.diagnostic_columns(),
            [
                ("diagnostic", "jsonb", "YES"),
                ("diagnostic_revision", "bigint", "NO"),
                ("diagnostic_updated_at", "timestamp with time zone", "YES"),
            ],
        )
        observed_1 = (
            operation_diagnostics_scenario.preview_verify_and_repeated_apply_preserve_old_data_and_version_database_11()
        )
        self.assertEqual(
            observed_1, {"id": 1, "diagnostic": None, "diagnostic_revision": 0, "diagnostic_updated_at": None}
        )

    def test_refuses_wrong_domain_or_bad_column_definition(self):
        from tools.migrations.migrate_operation_diagnostics import migrate

        operation_diagnostics_database_facts1.refuses_wrong_domain_or_bad_column_definition_facts_1()
        with self.assertRaisesRegex(RuntimeError, "v4"):
            migrate("apply")
        self.assertEqual(self.diagnostic_columns(), [])
        operation_diagnostics_scenario.refuses_wrong_domain_or_bad_column_definition_database_5(self.domain_id)
        with self.assertRaisesRegex(RuntimeError, "diagnostic_revision"):
            migrate("apply")
        self.assertEqual(self.versions(), [4])
        self.assertEqual(self.diagnostic_columns(), [("diagnostic_revision", "bigint", "YES")])

    def test_runtime_requires_marker_and_rejects_damaged_v5(self):
        from tools.migrations.migrate_operation_diagnostics import migrate

        migrate("apply")
        operation_diagnostics_database_facts1.runtime_requires_marker_and_rejects_damaged_v5_facts_2()
        with patch.object(schema, "_FORCE_SCHEMA_CHECK", False):
            with self.assertRaisesRegex(RuntimeError, "migrate_operation_diagnostics"):
                hooks.ensure_diagnostic_schema(self.domain_id)
        migrate("apply")
        operation_diagnostics_scenario.runtime_requires_marker_and_rejects_damaged_v5_database_6()
        with patch.object(schema, "_FORCE_SCHEMA_CHECK", False):
            with self.assertRaisesRegex(RuntimeError, "diagnostic_revision"):
                hooks.ensure_diagnostic_schema(self.domain_id)
        self.assertFalse(migrate("verify")["ready"])

    def test_marker_write_failure_rolls_back_columns(self):
        from psycopg.errors import CheckViolation
        from tools.migrations.migrate_operation_diagnostics import migrate

        operation_diagnostics_transaction_facts1.marker_write_failure_rolls_back_columns_facts_1()
        try:
            with self.assertRaises(CheckViolation):
                migrate("apply")
            self.assertEqual(self.diagnostic_columns(), [])
            self.assertEqual(self.versions(), [4])
        finally:
            operation_diagnostics_database_facts1.marker_write_failure_rolls_back_columns_facts_3()
