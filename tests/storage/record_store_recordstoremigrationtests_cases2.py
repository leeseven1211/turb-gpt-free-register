"""RecordStoreMigrationTests 的分组测试；原测试类保留收集身份和生命周期。"""

from unittest.mock import patch
from core.storage import records as rs
from tests.storage_support import record_transaction_probes as probes
from tests.storage_support import record_store_row_facts1
from tests.storage_support import record_store_recordstoremigrationtests_cases2_transaction_facts1


class RecordStoreMigrationTestsCases2:
    def test_v6_upgrades_existing_v5_tables_with_created_date_snapshot_presence_and_cover_indexes(self):
        record_store_row_facts1.v6_upgrades_existing_v5_tables_with_created_date_snapshot_presence_and_cover_indexes_init_27()
        account_id = record_store_recordstoremigrationtests_cases2_transaction_facts1.v6_upgrades_existing_v5_tables_with_created_date_snapshot_presence_and_cover_indexes_facts_1()

        with (
            patch.object(rs, "_READY_KEY", ""),
            patch.object(rs, "_apply_record_schema", wraps=rs._apply_record_schema) as apply_v1,
            patch.object(rs, "_ensure_ui_query_columns", wraps=rs._ensure_ui_query_columns) as apply_v4,
            patch.object(rs, "_ensure_ui_query_indexes_r2", wraps=rs._ensure_ui_query_indexes_r2) as apply_v5,
        ):
            record_store_row_facts1.v6_upgrades_existing_v5_tables_with_created_date_snapshot_presence_and_cover_indexes_init_28()
        apply_v1.assert_not_called()
        apply_v4.assert_not_called()
        apply_v5.assert_not_called()

        completed, projection, indexes = probes.v6_projection_facts(account_id, self.schema)
        self.assertTrue(completed)
        self.assertEqual(projection, ("2026-11-26", "none"))
        for idx_name, definition in indexes:
            self.assertIsNotNone(definition, idx_name)
