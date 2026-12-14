"""QueryTests 的分组测试；原测试类保留收集身份和生命周期。"""

from core.storage import records as rs
from tests.storage_support import record_store_row_facts2


class QueryTestsCases1:
    def test_archived_filter_and_default_ordering(self):
        rows = record_store_row_facts2.archived_filter_and_default_ordering_list_rows_53((False,))
        self.assertEqual([r["email"] for r in rows], ["q2@example.test", "q1@example.test"])

    def test_lookup_by_email_is_case_insensitive(self):
        row = record_store_row_facts2.lookup_by_email_is_case_insensitive_get_row_by_54()
        self.assertIsNotNone(row)
        self.assertEqual(row["email"], "q1@example.test")

    def test_jsonb_substring_search_covers_sparse_fields(self):
        record_store_row_facts2.jsonb_substring_search_covers_sparse_fields_insert_row_55(
            {"email": "q4@example.test", "user_name": "独特名字"}
        )
        rows = record_store_row_facts2.jsonb_substring_search_covers_sparse_fields_list_rows_56(("%独特名字%",))
        self.assertEqual([r["email"] for r in rows], ["q4@example.test"])

    def test_sync_identity_keeps_migrated_ids(self):
        record_store_row_facts2.sync_identity_keeps_migrated_ids_insert_row_57(
            {"id": 500, "job_uuid": "u-500", "status": "success"}
        )
        record_store_row_facts2.sync_identity_keeps_migrated_ids_sync_identity_58()
        new_id = record_store_row_facts2.sync_identity_keeps_migrated_ids_insert_row_59(
            {"job_uuid": "u-next", "status": "queued"}
        )
        self.assertGreater(new_id, 500)

    def test_init_repairs_identity_sequences_after_explicit_import_ids(self):
        record_store_row_facts2.init_repairs_identity_sequences_after_explicit_import_ids_insert_row_60(
            {"id": 500, "email": "imported@example.test", "status": "available"}
        )
        rs.reset_ready()
        record_store_row_facts2.init_repairs_identity_sequences_after_explicit_import_ids_init_61()

        new_id = record_store_row_facts2.init_repairs_identity_sequences_after_explicit_import_ids_insert_row_62(
            {"email": "after-import@example.test", "status": "available"}
        )
        self.assertGreater(new_id, 500)

    def test_pools_are_separate_tables(self):
        record_store_row_facts2.pools_are_separate_tables_insert_row_63(
            {"email": "same@example.test", "status": "available"}
        )
        record_store_row_facts2.pools_are_separate_tables_insert_row_64(
            {"email": "same@example.test", "status": "used"}
        )
        self.assertEqual(record_store_row_facts2.pools_are_separate_tables_get_row_by_65()["status"], "available")
        self.assertEqual(record_store_row_facts2.pools_are_separate_tables_get_row_by_66()["status"], "used")
