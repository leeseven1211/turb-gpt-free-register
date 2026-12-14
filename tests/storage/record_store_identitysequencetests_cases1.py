"""IdentitySequenceTests 的分组测试；原测试类保留收集身份和生命周期。"""

from core.storage import records as rs
from tests.storage_support import record_store_row_facts2
from tests.storage_support import record_store_row_facts3
from tests.storage_support import record_store_database_facts1


class IdentitySequenceTestsCases1:
    def test_repeated_init_does_not_consume_synchronized_identity(self):
        record_store_row_facts2.repeated_init_does_not_consume_synchronized_identity_init_67()
        first_id = record_store_row_facts2.repeated_init_does_not_consume_synchronized_identity_insert_row_68(
            {"job_uuid": "u-first", "status": "queued"}
        )
        self.assertEqual(first_id, 1)

        rs.reset_ready()
        record_store_row_facts2.repeated_init_does_not_consume_synchronized_identity_init_69()
        rs.reset_ready()
        record_store_row_facts2.repeated_init_does_not_consume_synchronized_identity_init_70()

        next_id = record_store_row_facts2.repeated_init_does_not_consume_synchronized_identity_insert_row_71(
            {"job_uuid": "u-next", "status": "queued"}
        )
        self.assertEqual(next_id, 2)

    def test_empty_identity_table_starts_at_one(self):
        record_store_row_facts2.empty_identity_table_starts_at_one_init_72()
        first_id = record_store_row_facts2.empty_identity_table_starts_at_one_insert_row_73(
            {"email": "first@example.test", "status": "available"}
        )
        self.assertEqual(first_id, 1)

    def test_explicit_import_id_is_repaired_without_a_startup_gap(self):
        record_store_row_facts2.explicit_import_id_is_repaired_without_a_startup_gap_init_74()
        imported_id = record_store_row_facts2.explicit_import_id_is_repaired_without_a_startup_gap_insert_row_75(
            {"id": 500, "job_uuid": "u-imported", "status": "success"}
        )
        self.assertEqual(imported_id, 500)

        rs.reset_ready()
        record_store_row_facts2.explicit_import_id_is_repaired_without_a_startup_gap_init_76()
        rs.reset_ready()
        record_store_row_facts2.explicit_import_id_is_repaired_without_a_startup_gap_init_77()

        next_id = record_store_row_facts2.explicit_import_id_is_repaired_without_a_startup_gap_insert_row_78(
            {"job_uuid": "u-after-import", "status": "queued"}
        )
        self.assertEqual(next_id, 501)

    def test_history_table_without_identity_sequence_does_not_block_init(self):
        record_store_database_facts1.history_table_without_identity_sequence_does_not_block_init_facts_5()

        rs.reset_ready()
        record_store_row_facts2.history_table_without_identity_sequence_does_not_block_init_init_79()
        imported_id = record_store_row_facts2.history_table_without_identity_sequence_does_not_block_init_insert_row_80(
            {"id": 77, "email": "legacy@example.test", "status": "available"}
        )
        self.assertEqual(imported_id, 77)

        rs.reset_ready()
        record_store_row_facts3.history_table_without_identity_sequence_does_not_block_init_init_81()
        self.assertEqual(
            record_store_row_facts3.history_table_without_identity_sequence_does_not_block_init_get_row_82(imported_id)[
                "email"
            ],
            "legacy@example.test",
        )
