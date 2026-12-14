"""共享实体表迁移必须经过真实 ORM，同时保持字典契约和 SQL 次数。"""
from core.storage import records as rs
from tests.storage_support.orm_rows import (
    assert_identity_mapping_reused, assert_row_lock_held, create_explicit_spec_table,
    database_error, mapped_operations, query_count, raw_boolean_account, required_payload,
)
from tests.support_pg import PostgresTestCase


class ORMRecordRowsTests(PostgresTestCase):
    def setUp(self):
        rs.init()

    def test_all_registered_tables_use_mapped_insert_and_lookup(self):
        rs.get_row(rs.ACCOUNTS, -1)  # 初次方言探测不计入热路径。
        for spec in rs.ALL_TABLES:
            with self.subTest(table=spec.name), mapped_operations() as mapped, query_count() as count:
                row_id = rs.insert_row(spec, {**required_payload(spec), "sparse": ["中文", 2]})
                row = rs.get_row(spec, row_id)
                self.assertEqual(count.count, 2)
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
        with mapped_operations() as mapped, query_count() as count:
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
        with mapped_operations() as mapped, query_count() as count:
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
                with mapped_operations() as mapped, query_count() as count:
                    repeated = rs.upsert_row_by(spec, key, {key: value, "second": 2})
                    absent = rs.insert_row_if_absent(spec, key, {key: value, "first": "overwrite"})
                self.assertEqual(count.count, 2)
                self.assertEqual(mapped["write"], [spec.name] * 2)
                self.assertEqual(original, repeated)
                self.assertIsNone(absent)
                row = rs.get_row(spec, original)
                self.assertEqual((row["first"], row["second"], row["created_at"]), (1, 2, "old"))

    def test_batch_mutations_are_mapped_without_reading_each_row(self):
        ids = [rs.insert_row(rs.ACCOUNTS, {"email": f"batch-{index}@example.test"}) for index in range(3)]
        with mapped_operations() as mapped, query_count() as count:
            self.assertEqual(rs.patch_rows_where(rs.ACCOUNTS, changes={"note": "first"},
                             where="id = ANY(%s)", params=(ids,)), 3)
            changed = rs.patch_rows_where_returning(rs.ACCOUNTS, changes={"note": "second"},
                          where="id = ANY(%s)", params=(ids,), id_only=True)
            self.assertEqual({row["id"] for row in changed}, set(ids))
            changed = rs.patch_rows_where_returning(rs.ACCOUNTS, changes={"note": "third"},
                          where="id = %s", params=(ids[0],))
            self.assertEqual(changed[0]["note"], "third")
            self.assertTrue(rs.claim_row(rs.ACCOUNTS, ids[0], changes={"note": "claimed"},
                            guard="data->>'note' = %s", guard_params=("third",)))
            deleted = rs.delete_rows_where_returning(rs.ACCOUNTS, where="id = ANY(%s)", params=(ids,))
        self.assertEqual(count.count, 5)
        self.assertEqual(mapped["write"], [rs.ACCOUNTS.name] * 5)
        self.assertEqual(len(deleted), 3)
        self.assertEqual(next(row for row in deleted if row["id"] == ids[0])["note"], "claimed")

    def test_trusted_predicates_preserve_percent_casts_and_literal_colons(self):
        rs.insert_row(rs.ACCOUNTS, {"email": "literal@example.test", "url": "scheme:literal"})
        rows = rs.list_rows(rs.ACCOUNTS, where="email LIKE 'literal%%'::text "
                           "AND data->>'url' = 'scheme:literal' AND id = %s::bigint", params=(1,))
        self.assertEqual(len(rows), 1)

    def test_json_text_in_promoted_column_keeps_database_json_semantics(self):
        row_id = rs.insert_row(rs.ACCOUNTS, {
            "email": "json@example.test", "chatgpt_session": '{"synthetic": {"value": 1}}',
        })
        self.assertEqual(rs.get_row(rs.ACCOUNTS, row_id)["chatgpt_session"], {"synthetic": {"value": 1}})
        found = rs.get_row_by(rs.ACCOUNTS, "chatgpt_session", '{"synthetic": {"value": 1}}')
        self.assertIsNotNone(found)
        self.assertEqual(found["id"], row_id)
        rs.patch_row(rs.ACCOUNTS, row_id, {"chatgpt_session": None})
        self.assertIsNone(rs.get_row(rs.ACCOUNTS, row_id)["chatgpt_session"])
        self.assertEqual(rs.count_rows(rs.ACCOUNTS, where="chatgpt_session IS NULL"), 1)
        rs.patch_row(rs.ACCOUNTS, row_id, {"chatgpt_session": "null"})
        self.assertEqual(rs.count_rows(rs.ACCOUNTS, where="chatgpt_session IS NULL"), 0)
        self.assertEqual(rs.count_rows(rs.ACCOUNTS, where="chatgpt_session = 'null'::jsonb"), 1)

    def test_guard_or_does_not_claim_a_different_row(self):
        first = rs.insert_row(rs.ACCOUNTS, {"email": "guard-one@example.test", "note": "second"})
        second = rs.insert_row(rs.ACCOUNTS, {"email": "guard-two@example.test", "note": "second"})
        self.assertTrue(rs.claim_row(rs.ACCOUNTS, first, changes={"note": "claimed"},
                        guard="data->>'note' = %s OR data->>'note' = %s", guard_params=("first", "second")))
        self.assertEqual(rs.get_row(rs.ACCOUNTS, second)["note"], "second")

    def test_locked_candidate_skips_the_other_transactions_claim(self):
        ids = [rs.insert_row(rs.JOBS, {"job_uuid": f"locked-{index}", "status": "queued"}) for index in range(2)]
        with rs.transaction() as first, rs.transaction() as second:
            with query_count() as count:
                claimed = rs.claim_next_row(rs.JOBS, changes={"status": "running"},
                                           where="status = %s", params=("queued",), conn=first)
                other = rs.claim_next_row(rs.JOBS, changes={"status": "running"},
                                         where="status = %s", params=("queued",), conn=second)
            self.assertEqual(count.count, 2)
            self.assertEqual((claimed["id"], other["id"]), tuple(ids))

    def test_for_update_lock_remains_owned_by_caller_and_identity_is_shared(self):
        row_id = rs.insert_row(rs.ACCOUNTS, {"email": "lock@example.test"})
        assert_identity_mapping_reused(self)
        assert_row_lock_held(self, rs.ACCOUNTS, row_id)
        self.assertIsNotNone(rs.get_row(rs.ACCOUNTS, row_id))

    def test_explicit_table_spec_keeps_its_existing_crud_contract(self):
        spec = create_explicit_spec_table()
        with mapped_operations() as mapped:
            row_id = rs.insert_row(spec, {"name": "synthetic", "sparse": "kept"})
            self.assertEqual(rs.get_row(spec, row_id)["sparse"], "kept")
            self.assertTrue(rs.patch_row(spec, row_id, {"sparse": "changed"}))
            self.assertEqual(rs.delete_rows(spec, [row_id]), 1)
        self.assertEqual(mapped["flush"], [spec.name])
        self.assertEqual(mapped["select"], [spec.name])
        self.assertEqual(mapped["write"], [spec.name] * 2)

    def test_boolean_inputs_keep_database_casting_and_error_types(self):
        raw_id = raw_boolean_account("native-bool@example.test", "false")
        self.assertFalse(rs.get_row(rs.ACCOUNTS, raw_id)["archived"])
        row_id = rs.insert_row(rs.ACCOUNTS, {"email": "mapped-bool@example.test", "archived": "false"})
        self.assertFalse(rs.get_row(rs.ACCOUNTS, row_id)["archived"])
        self.assertFalse(rs.get_row_by(rs.ACCOUNTS, "archived", "false")["archived"])
        rs.patch_row(rs.ACCOUNTS, row_id, {"archived": "yes"})
        self.assertTrue(rs.get_row(rs.ACCOUNTS, row_id)["archived"])
        with database_error(self, "DatatypeMismatch"):
            raw_boolean_account("native-bad@example.test", 1)
        with database_error(self, "DatatypeMismatch"):
            rs.insert_row(rs.ACCOUNTS, {"email": "mapped-bad@example.test", "archived": 1})
        with database_error(self, "InvalidTextRepresentation"):
            rs.patch_row(rs.ACCOUNTS, row_id, {"archived": "synthetic-invalid"})
        with database_error(self, "NotNullViolation"):
            rs.insert_row(rs.ACCOUNTS, {"email": "mapped-null@example.test", "archived": None})

    def test_xmin_guard_preserves_stale_snapshot_rejection_in_one_command(self):
        row_id = rs.insert_row(rs.ACCOUNTS, {"email": "version@example.test", "note": "original"})
        original = rs.get_row(rs.ACCOUNTS, row_id, include_version=True)["__record_version"]
        rs.patch_row(rs.ACCOUNTS, row_id, {"note": "newer"})
        current = rs.get_row(rs.ACCOUNTS, row_id, include_version=True)["__record_version"]
        self.assertNotEqual(original, current)
        with mapped_operations() as mapped, query_count() as count:
            self.assertFalse(rs.patch_row_if_version(rs.ACCOUNTS, row_id, {"note": "stale"}, original))
            self.assertFalse(rs.patch_row_if_version(rs.ACCOUNTS, row_id, {"note": "none"}, None))
            self.assertTrue(rs.patch_row_if_version(rs.ACCOUNTS, row_id, {"note": "accepted"}, current))
        self.assertEqual(count.count, 3)
        self.assertEqual(mapped["write"], [rs.ACCOUNTS.name] * 3)
        self.assertEqual(rs.get_row(rs.ACCOUNTS, row_id)["note"], "accepted")
