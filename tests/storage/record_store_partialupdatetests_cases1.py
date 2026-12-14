"""PartialUpdateTests 的分组测试；原测试类保留收集身份和生命周期。"""

import threading
from unittest.mock import patch
from core.storage import records as rs
from tests.storage_support import record_transaction_probes as probes
from tests.storage_support import record_store_row_facts1


class PartialUpdateTestsCases1:
    def test_patch_touches_only_named_fields(self):
        record_store_row_facts1.patch_touches_only_named_fields_patch_row_31(self.acc_id, {"note": "新备注"})
        row = record_store_row_facts1.patch_touches_only_named_fields_get_row_32(self.acc_id)
        self.assertEqual(row["note"], "新备注")
        self.assertEqual(row["access_token"], "token-original")

    def test_patch_returning_ids_only_preserves_guard_without_merging_sparse_data(self):
        busy_id = (
            record_store_row_facts1.patch_returning_ids_only_preserves_guard_without_merging_sparse_data_insert_row_33(
                {"email": "busy@example.test", "plan_check_status": "running", "note": "busy-note"}
            )
        )
        with patch.object(rs, "_merge", side_effect=AssertionError("ID-only must not merge account data")):
            rows = record_store_row_facts1.patch_returning_ids_only_preserves_guard_without_merging_sparse_data_patch_rows_where_returning_36(
                {"plan_check_status": "queued", "note": "new-note"}, ([self.acc_id, busy_id, 999999], "running")
            )
        self.assertEqual(rows, [{"id": self.acc_id}])
        account = (
            record_store_row_facts1.patch_returning_ids_only_preserves_guard_without_merging_sparse_data_get_row_34(
                self.acc_id
            )
        )
        self.assertEqual(account["plan_check_status"], "queued")
        self.assertEqual(account["note"], "new-note")
        self.assertEqual(account["access_token"], "token-original")
        busy = record_store_row_facts1.patch_returning_ids_only_preserves_guard_without_merging_sparse_data_get_row_35(
            busy_id
        )
        self.assertEqual(busy["plan_check_status"], "running")
        self.assertEqual(busy["note"], "busy-note")

    def test_patch_returning_defaults_to_full_merged_business_rows(self):
        rows = (
            record_store_row_facts1.patch_returning_defaults_to_full_merged_business_rows_patch_rows_where_returning_37(
                {"plan_check_status": "queued", "note": "new-note"}, (self.acc_id,)
            )
        )
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["id"], self.acc_id)
        self.assertEqual(row["email"], "merge@example.test")
        self.assertEqual(row["plan_check_status"], "queued")
        self.assertEqual(row["note"], "new-note")
        self.assertEqual(row["access_token"], "token-original")
        self.assertTrue(row["updated_at"])
        self.assertNotIn("data", row)
        self.assertNotIn("deactivated", row)

    def test_patch_returning_borrowed_connection_rolls_back_in_both_modes(self):
        for id_only in (False, True):
            with self.subTest(id_only=id_only):
                with self.assertRaisesRegex(RuntimeError, "rollback"):
                    with probes.account_patch_transaction(self.acc_id, id_only=id_only) as (rows, status):
                        self.assertEqual([row["id"] for row in rows], [self.acc_id])
                        self.assertEqual(status, "queued")
                        raise RuntimeError("rollback")
                account = (
                    record_store_row_facts1.patch_returning_borrowed_connection_rolls_back_in_both_modes_get_row_38(
                        self.acc_id
                    )
                )
                self.assertIsNone(account["plan_check_status"])
                self.assertEqual(account["note"], "原备注")
                self.assertEqual(account["access_token"], "token-original")

    def test_concurrent_patches_of_distinct_fields_both_survive(self):
        """旧的读全量→改→写全量在这里会丢掉其中一个改动。"""
        errors = []

        def write(field: str, value: str):
            try:
                record_store_row_facts1.concurrent_patches_of_distinct_fields_both_survive_patch_row_40(
                    self.acc_id, {field: value}
                )
            except Exception as exc:  # pragma: no cover - 出错时给出可读信息
                errors.append(f"{field}: {exc}")

        threads = [
            threading.Thread(target=write, args=("live_check_error", "错误A")),
            threading.Thread(target=write, args=("plan_check_error", "错误B")),
            threading.Thread(target=write, args=("note", "备注C")),
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(errors, [])
        row = record_store_row_facts1.concurrent_patches_of_distinct_fields_both_survive_get_row_39(self.acc_id)
        self.assertEqual(row["live_check_error"], "错误A")
        self.assertEqual(row["plan_check_error"], "错误B")
        self.assertEqual(row["note"], "备注C")
        self.assertEqual(row["access_token"], "token-original")
