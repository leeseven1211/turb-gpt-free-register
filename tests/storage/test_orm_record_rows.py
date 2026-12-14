"""共享实体表迁移必须经过真实 ORM，同时保持字典契约和 SQL 次数。"""
from core.storage import records as rs
from tests.storage.test_query_efficiency import _QueryCounter
from tests.storage_support.orm_rows import mapped_operations, required_payload
from tests.support_pg import PostgresTestCase


class ORMRecordRowsTests(PostgresTestCase):
    def setUp(self):
        rs.init()

    def test_all_registered_tables_use_mapped_insert_and_lookup(self):
        for spec in rs.ALL_TABLES:
            with self.subTest(table=spec.name), mapped_operations() as mapped:
                row_id = rs.insert_row(spec, {**required_payload(spec), "sparse": ["中文", 2]})
                row = rs.get_row(spec, row_id)
                self.assertEqual(mapped["flush"], [spec.name])
                self.assertEqual(mapped["select"], [spec.name])
                self.assertEqual(row["sparse"], ["中文", 2])
                self.assertEqual(row["id"], row_id)
                self.assertNotIn("data", row)

    def test_read_projection_and_predicates_are_mapped_without_extra_queries(self):
        row_id = rs.insert_row(rs.ACCOUNTS, {
            "email": "Synthetic@example.test", "note": "中文", "large": "discard",
            "access_token": "synthetic", "chatgpt_session": {"synthetic": True},
        })
        with mapped_operations() as mapped, _QueryCounter() as count:
            rows = rs.list_rows(rs.ACCOUNTS, where="lower(email) = lower(%s)",
                                params=("synthetic@example.test",), include_version=True,
                                data_exclude=("large",), exclude_columns=("chatgpt_session",))
            found = rs.get_row_by(rs.ACCOUNTS, "email", "synthetic@example.test", lower=True)
            total = rs.count_rows(rs.ACCOUNTS, where="id = ANY(%s)", params=([row_id],))
        self.assertEqual(count.count, 3)
        self.assertEqual(mapped["select"], [rs.ACCOUNTS.name] * 3)
        self.assertEqual(total, 1)
        self.assertEqual(found["id"], row_id)
        self.assertEqual(rows[0]["note"], "中文")
        self.assertNotIn("large", rows[0])
        self.assertIsNone(rows[0]["chatgpt_session"])
        self.assertTrue(rows[0]["__record_version"])

    def test_simple_writes_are_one_mapped_command_and_preserve_defaults(self):
        row_id = rs.insert_row(rs.ACCOUNTS, {"email": "simple@example.test", "first": 1, "remove": 1})
        with mapped_operations() as mapped, _QueryCounter() as count:
            self.assertTrue(rs.patch_row(rs.ACCOUNTS, row_id, {"second": 2}, remove_data_keys=("remove",)))
            self.assertEqual(rs.delete_rows(rs.ACCOUNTS, [row_id + 100]), 0)
        self.assertEqual(count.count, 2)
        self.assertEqual(mapped["write"], [rs.ACCOUNTS.name] * 2)
        row = rs.get_row(rs.ACCOUNTS, row_id)
        self.assertFalse(row["archived"])
        self.assertEqual((row["first"], row["second"]), (1, 2))
        self.assertNotIn("remove", row)

    def test_conflict_writes_use_mapping_and_keep_original_creation_time(self):
        for spec, key, value in ((rs.ACCOUNTS, "email", "upsert@example.test"),
                                 (rs.CODEX_CREDENTIALS, "filename", "synthetic.json")):
            with self.subTest(table=spec.name):
                original = rs.upsert_row_by(spec, key, {key: value, "created_at": "old", "first": 1})
                with mapped_operations() as mapped, _QueryCounter() as count:
                    repeated = rs.upsert_row_by(spec, key, {key: value, "second": 2})
                    absent = rs.insert_row_if_absent(spec, key, {key: value, "first": "overwrite"})
                self.assertEqual(count.count, 2)
                self.assertEqual(mapped["write"], [spec.name] * 2)
                self.assertEqual(original, repeated)
                self.assertIsNone(absent)
                row = rs.get_row(spec, original)
                self.assertEqual((row["first"], row["second"], row["created_at"]), (1, 2, "old"))
