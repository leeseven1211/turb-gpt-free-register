"""共享实体表迁移必须经过真实 ORM，同时保持字典契约和 SQL 次数。"""

from core.storage import records as rs
from tests.storage_support.orm_rows import (
    assert_identity_mapping_reused,
    database_error,
    mapped_operations,
    query_count,
    raw_boolean_account,
    required_payload,
)
from tests.support_pg import PostgresTestCase
from tests.storage_support import orm_record_cases as probes
from tests.storage_support import record_fixtures
from tests.storage_support import orm_record_rows_row_facts1


class ORMRecordRowsTests(PostgresTestCase):
    def setUp(self):
        orm_record_rows_row_facts1.setUp_init_1()

    def test_all_registered_tables_use_mapped_insert_and_lookup(self):
        record_fixtures.snapshot_account(-1)  # 初次方言探测不计入热路径。
        for spec in rs.ALL_TABLES:
            with self.subTest(table=spec.name), mapped_operations() as mapped, query_count() as count:
                row_id, row = probes.registered_roundtrip(spec.name, {**required_payload(spec), "sparse": ["中文", 2]})
                self.assertEqual(count.count, 2)
                self.assertEqual(mapped["flush"], [spec.name])
                self.assertEqual(mapped["select"], [spec.name])
                self.assertEqual(row["sparse"], ["中文", 2])
                self.assertEqual(row["id"], row_id)
                self.assertNotIn("data", row)

    def test_read_projection_and_predicates_are_mapped_without_extra_queries(self):
        row_id = record_fixtures.create_account(
            {
                "email": "Synthetic@example.test",
                "note": "中文",
                "large": "discard",
                "access_token": "synthetic",
                "chatgpt_session": {"synthetic": True},
            }
        )
        with mapped_operations() as mapped, query_count() as count:
            rows = (
                orm_record_rows_row_facts1.read_projection_and_predicates_are_mapped_without_extra_queries_list_rows_2(
                    ("synthetic@example.test",)
                )
            )
            found = orm_record_rows_row_facts1.read_projection_and_predicates_are_mapped_without_extra_queries_get_row_by_3()
            total = (
                orm_record_rows_row_facts1.read_projection_and_predicates_are_mapped_without_extra_queries_count_rows_4(
                    ([row_id],)
                )
            )
        self.assertEqual(count.count, 3)
        self.assertEqual(mapped["select"], [rs.ACCOUNTS.name] * 3)
        self.assertEqual(total, 1)
        self.assertEqual(found["id"], row_id)
        self.assertEqual(rows[0]["note"], "中文")
        self.assertNotIn("large", rows[0])
        self.assertIsNone(rows[0]["chatgpt_session"])
        self.assertTrue(rows[0]["__record_version"])

    def test_simple_writes_are_one_mapped_command_and_preserve_defaults(self):
        row_id = record_fixtures.create_account({"email": "simple@example.test", "first": 1, "remove": 1})
        with mapped_operations() as mapped, query_count() as count:
            self.assertTrue(
                orm_record_rows_row_facts1.simple_writes_are_one_mapped_command_and_preserve_defaults_patch_row_5(
                    row_id, {"second": 2}
                )
            )
            self.assertEqual(
                orm_record_rows_row_facts1.simple_writes_are_one_mapped_command_and_preserve_defaults_delete_rows_6(
                    [row_id + 100]
                ),
                0,
            )
        self.assertEqual(count.count, 2)
        self.assertEqual(mapped["write"], [rs.ACCOUNTS.name] * 2)
        row = record_fixtures.snapshot_account(row_id)
        self.assertFalse(row["archived"])
        self.assertEqual((row["first"], row["second"]), (1, 2))
        self.assertNotIn("remove", row)

    def test_conflict_writes_use_mapping_and_keep_original_creation_time(self):
        for spec, key, value in (
            (rs.ACCOUNTS, "email", "upsert@example.test"),
            (rs.CODEX_CREDENTIALS, "filename", "synthetic.json"),
        ):
            with self.subTest(table=spec.name):
                original = probes.upsert_conflict_record(spec.name, {key: value, "created_at": "old", "first": 1})
                with mapped_operations() as mapped, query_count() as count:
                    repeated = probes.upsert_conflict_record(spec.name, {key: value, "second": 2})
                    absent = probes.absent_conflict_record(spec.name, {key: value, "first": "overwrite"})
                self.assertEqual(count.count, 2)
                self.assertEqual(mapped["write"], [spec.name] * 2)
                self.assertEqual(original, repeated)
                self.assertIsNone(absent)
                row = probes.conflict_record_snapshot(spec.name, original)
                self.assertEqual((row["first"], row["second"], row["created_at"]), (1, 2, "old"))

    def test_batch_mutations_are_mapped_without_reading_each_row(self):
        ids = [record_fixtures.create_account({"email": f"batch-{index}@example.test"}) for index in range(3)]
        with mapped_operations() as mapped, query_count() as count:
            self.assertEqual(
                orm_record_rows_row_facts1.batch_mutations_are_mapped_without_reading_each_row_patch_rows_where_10(
                    {"note": "first"}, (ids,)
                ),
                3,
            )
            changed = orm_record_rows_row_facts1.batch_mutations_are_mapped_without_reading_each_row_patch_rows_where_returning_7(
                {"note": "second"}, (ids,)
            )
            self.assertEqual({row["id"] for row in changed}, set(ids))
            changed = orm_record_rows_row_facts1.batch_mutations_are_mapped_without_reading_each_row_patch_rows_where_returning_8(
                {"note": "third"}, (ids[0],)
            )
            self.assertEqual(changed[0]["note"], "third")
            self.assertTrue(
                orm_record_rows_row_facts1.batch_mutations_are_mapped_without_reading_each_row_claim_row_11(
                    ids[0], {"note": "claimed"}, ("third",)
                )
            )
            deleted = orm_record_rows_row_facts1.batch_mutations_are_mapped_without_reading_each_row_delete_rows_where_returning_9(
                (ids,)
            )
        self.assertEqual(count.count, 5)
        self.assertEqual(mapped["write"], [rs.ACCOUNTS.name] * 5)
        self.assertEqual(len(deleted), 3)
        self.assertEqual(next(row for row in deleted if row["id"] == ids[0])["note"], "claimed")

    def test_trusted_predicates_preserve_percent_casts_and_literal_colons(self):
        record_fixtures.create_account({"email": "literal@example.test", "url": "scheme:literal"})
        rows = orm_record_rows_row_facts1.trusted_predicates_preserve_percent_casts_and_literal_colons_list_rows_12(
            (1,)
        )
        self.assertEqual(len(rows), 1)

    def test_json_text_in_promoted_column_keeps_database_json_semantics(self):
        row_id = record_fixtures.create_account(
            {
                "email": "json@example.test",
                "chatgpt_session": '{"synthetic": {"value": 1}}',
            }
        )
        self.assertEqual(record_fixtures.snapshot_account(row_id)["chatgpt_session"], {"synthetic": {"value": 1}})
        found = orm_record_rows_row_facts1.json_text_in_promoted_column_keeps_database_json_semantics_get_row_by_13()
        self.assertIsNotNone(found)
        self.assertEqual(found["id"], row_id)
        record_fixtures.update_account(row_id, {"chatgpt_session": None})
        self.assertIsNone(record_fixtures.snapshot_account(row_id)["chatgpt_session"])
        self.assertEqual(
            orm_record_rows_row_facts1.json_text_in_promoted_column_keeps_database_json_semantics_count_rows_14(), 1
        )
        record_fixtures.update_account(row_id, {"chatgpt_session": "null"})
        self.assertEqual(
            orm_record_rows_row_facts1.json_text_in_promoted_column_keeps_database_json_semantics_count_rows_15(), 0
        )
        self.assertEqual(
            orm_record_rows_row_facts1.json_text_in_promoted_column_keeps_database_json_semantics_count_rows_16(), 1
        )

    def test_guard_or_does_not_claim_a_different_row(self):
        first = record_fixtures.create_account({"email": "guard-one@example.test", "note": "second"})
        second = record_fixtures.create_account({"email": "guard-two@example.test", "note": "second"})
        self.assertTrue(
            orm_record_rows_row_facts1.guard_or_does_not_claim_a_different_row_claim_row_17(
                first, {"note": "claimed"}, ("first", "second")
            )
        )
        self.assertEqual(record_fixtures.snapshot_account(second)["note"], "second")

    def test_locked_candidate_skips_the_other_transactions_claim(self):
        ids = [
            record_fixtures.create_registration_job({"job_uuid": f"locked-{index}", "status": "queued"})
            for index in range(2)
        ]
        claimed, other, query_total = probes.claim_two_queued_jobs()
        self.assertEqual(query_total, 2)
        self.assertEqual((claimed["id"], other["id"]), tuple(ids))

    def test_for_update_lock_remains_owned_by_caller_and_identity_is_shared(self):
        row_id = record_fixtures.create_account({"email": "lock@example.test"})
        assert_identity_mapping_reused(self)
        probes.assert_account_lock_held(self, row_id)
        self.assertIsNotNone(record_fixtures.snapshot_account(row_id))

    def test_explicit_table_spec_keeps_its_existing_crud_contract(self):
        spec = probes.ExplicitRecordFixture()
        with mapped_operations() as mapped:
            row_id = spec.create({"name": "synthetic", "sparse": "kept"})
            self.assertEqual(spec.snapshot(row_id)["sparse"], "kept")
            self.assertTrue(spec.update(row_id, {"sparse": "changed"}))
            self.assertEqual(spec.remove([row_id]), 1)
        self.assertEqual(mapped["flush"], [spec.name])
        self.assertEqual(mapped["select"], [spec.name])
        self.assertEqual(mapped["write"], [spec.name] * 2)

    def test_boolean_inputs_keep_database_casting_and_error_types(self):
        raw_id = raw_boolean_account("native-bool@example.test", "false")
        self.assertFalse(record_fixtures.snapshot_account(raw_id)["archived"])
        row_id = record_fixtures.create_account({"email": "mapped-bool@example.test", "archived": "false"})
        self.assertFalse(record_fixtures.snapshot_account(row_id)["archived"])
        self.assertFalse(
            orm_record_rows_row_facts1.boolean_inputs_keep_database_casting_and_error_types_get_row_by_18()["archived"]
        )
        record_fixtures.update_account(row_id, {"archived": "yes"})
        self.assertTrue(record_fixtures.snapshot_account(row_id)["archived"])
        with database_error(self, "DatatypeMismatch"):
            raw_boolean_account("native-bad@example.test", 1)
        with database_error(self, "DatatypeMismatch"):
            record_fixtures.create_account({"email": "mapped-bad@example.test", "archived": 1})
        with database_error(self, "InvalidTextRepresentation"):
            record_fixtures.update_account(row_id, {"archived": "synthetic-invalid"})
        with database_error(self, "NotNullViolation"):
            record_fixtures.create_account({"email": "mapped-null@example.test", "archived": None})

    def test_xmin_guard_preserves_stale_snapshot_rejection_in_one_command(self):
        row_id = record_fixtures.create_account({"email": "version@example.test", "note": "original"})
        original = record_fixtures.snapshot_account(row_id, include_version=True)["__record_version"]
        record_fixtures.update_account(row_id, {"note": "newer"})
        current = record_fixtures.snapshot_account(row_id, include_version=True)["__record_version"]
        self.assertNotEqual(original, current)
        with mapped_operations() as mapped, query_count() as count:
            self.assertFalse(
                orm_record_rows_row_facts1.xmin_guard_preserves_stale_snapshot_rejection_in_one_command_patch_row_if_version_19(
                    row_id, {"note": "stale"}, original
                )
            )
            self.assertFalse(
                orm_record_rows_row_facts1.xmin_guard_preserves_stale_snapshot_rejection_in_one_command_patch_row_if_version_20(
                    row_id, {"note": "none"}
                )
            )
            self.assertTrue(
                orm_record_rows_row_facts1.xmin_guard_preserves_stale_snapshot_rejection_in_one_command_patch_row_if_version_21(
                    row_id, {"note": "accepted"}, current
                )
            )
        self.assertEqual(count.count, 3)
        self.assertEqual(mapped["write"], [rs.ACCOUNTS.name] * 3)
        self.assertEqual(record_fixtures.snapshot_account(row_id)["note"], "accepted")
