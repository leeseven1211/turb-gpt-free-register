"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import psycopg
from core.storage.operations import bulk, bulk_common as common, store
from tests.storage_support import partial_counts_scenario


class PartialCountsTestsPart2:
    def test_missing_newer_snapshot_keeps_latest_existing_owned_run_evidence(self):
        batch, targets = self.make_batch(["attention_required"] * 3)
        self.add_source(targets[0], {"requested_status": "partial_success"})
        self.add_source(targets[1], {"requested_status": "failed"})
        missing = [self.add_source(target, {"requested_status": status}, generation=2,
                                   relation="owned_continuation", detached=True)
                   for target, status in zip(targets, ("failed", "partial_success", "partial_success"))]
        # 归档后 live FK 可以为空，snapshot 也可以指向已不存在的 Run。
        partial_counts_scenario.missing_newer_snapshot_keeps_latest_existing_owned_run_evidence_database_5(missing)
        before = self.stored_facts()
        expected = {"failed": 2, "partial_success": 1}
        self.assertEqual(expected, bulk.get_round(batch["id"], batch["round_id"])["counts"])
        self.assertEqual(expected, bulk.list_rounds(batch["id"])["items"][0]["counts"])
        self.assertEqual(expected, bulk.get_batch(batch["id"])["counts"])
        self.assertEqual(before, self.stored_facts())

    def test_historical_targets_cannot_lose_parents_omitted_from_round_query(self):
        batch, targets = self.legacy_batch()
        with store._connect() as conn, conn.cursor() as cur:
            for name, key, value in (("operation_selection_targets", "id", targets[0]["canonical_target_id"]),
                                     ("operation_batch_controls", "batch_id", batch["id"])):
                with self.subTest(parent=name), self.assertRaises(psycopg.errors.ForeignKeyViolation):
                    with conn.transaction():
                        cur.execute(f"DELETE FROM {common.table(name)} WHERE {key}=%s", (value,))
        self.assertEqual({"failed": 1, "partial_success": 1},
                         bulk.get_round(batch["id"], batch["round_id"])["counts"])

    def test_compatible_single_row_helper_never_mutates_input_counts(self):
        batch, _ = self.legacy_batch()
        explicit_round, first, original, round_input, round_original, row, second = partial_counts_scenario.compatible_single_row_helper_never_mutates_input_counts_database_2(batch)
        self.assertEqual(original, row)
        self.assertEqual(first, second)
        self.assertEqual({"attention_required": 1, "partial_success": 1}, first["counts"])
        self.assertEqual(round_original, round_input)
        self.assertEqual(-99, explicit_round["id"])
        self.assertEqual({"attention_required": 1, "partial_success": 1}, explicit_round["counts"])

    def test_compatible_helper_empty_counts_return_original_without_queries(self):
        with store._connect() as conn, conn.cursor() as cur:
            for row in ({}, {"counts": None}, {"counts": {}}, {"counts": {"attention_required": 0}},
                        {"counts": {"success": 1, "partial_success": 2}}):
                for round_id in (None, 123):
                    with self.subTest(row=row, round_id=round_id), self.measured_sql() as queries:
                        self.assertIs(row, common.preserve_partial_counts(cur, row, round_id=round_id))
                    self.assertEqual([], queries)
