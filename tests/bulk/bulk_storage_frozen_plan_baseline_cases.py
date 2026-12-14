"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from datetime import datetime
from core.storage import records
from core.storage.operations import bulk, bulk_common as common
from tests.storage_support import bulk_record_facts
from tests.storage_support import bulk_storage_scenario
from tests.storage_support import bulk_storage_facts as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import record_fixtures


class BulkStorageTestsPart3:
    def test_frozen_plan_baseline_preserves_array_order_nulls_and_nested_json_types(self):
        account_id = self.accounts(1)[0]
        payload = {
            "plan_check_countries": ["JP", "US"], "plan_check_partial": False,
            "plan_check_stale": {"reason": [1, None]}, "plan_checked_at": "fallback-time",
            "plan_check_country_results": [
                {"country": "JP", "status": "success", "checked_at": "first", "result": {"ok": True, "private": "omit"}, "stale": False},
                None, 5, [],
                {"country": ["US"], "status": {"nested": 1}, "checked_at": False,
                 "result": {"ok": {"value": None}}, "stale": 12},
                {"country": "GB", "result": "unexpected"},
            ],
            "account_promotions": [
                {"plan": "plus", "kind": "first", "stale": False, "expired": None, "expires_at": "later", "private": "omit"},
                None, "unexpected",
                {"plan": ["plus"], "kind": {"value": 2}, "stale": 0, "expired": "false", "expires_at": 20},
            ],
        }
        bulk_storage_scenario.frozen_plan_baseline_preserves_array_order_nulls_and_nested_json_types_database_3(account_id, payload)
        frozen = self.selection([account_id])
        plan = bulk.get_selection(frozen["id"])["targets"][0]["baseline"]["plan_check"]
        self.assertEqual(frozen["selected_at"], datetime.fromisoformat(plan.pop("frozen_at")))
        self.assertEqual({
            "product": "plus", "status": "success", "ok": True, "countries": ["JP", "US"],
            "partial": False, "checked_at": "stored-success-time", "plus_offer_kind": "none",
            "stale": {"reason": [1, None]},
            "country_results": [
                {"country": "JP", "status": "success", "checked_at": "first", "ok": True, "stale": False},
                {"country": None, "status": None, "checked_at": None, "ok": None, "stale": None},
                {"country": None, "status": None, "checked_at": None, "ok": None, "stale": None},
                {"country": None, "status": None, "checked_at": None, "ok": None, "stale": None},
                {"country": ["US"], "status": {"nested": 1}, "checked_at": False, "ok": {"value": None}, "stale": 12},
                {"country": "GB", "status": None, "checked_at": None, "ok": None, "stale": None},
            ],
            "promotions": [
                {"plan": "plus", "kind": "first", "stale": False, "expired": None, "expires_at": "later"},
                {"plan": None, "kind": None, "stale": None, "expired": None, "expires_at": None},
                {"plan": None, "kind": None, "stale": None, "expired": None, "expires_at": None},
                {"plan": ["plus"], "kind": {"value": 2}, "stale": 0, "expired": "false", "expires_at": 20},
            ],
        }, plan)

    def test_identity_preflight_crosses_chunks_and_preserves_complete_evidence(self):
        lifecycle.initialize_account_records()
        with facts.scope_1():
            observed_12 = facts.identity_preflight_crosses_chunks_and_preserves_complete_evidence_facts_12()
            emails = {row["id"]: row["email"] for row in observed_12}
        ids = sorted(emails, reverse=True)
        selected = bulk.create_selection(request_key="preflight-bounded-page", source={"kind": "ids", "ids": ids},
            operation_key="plan_check", parameters={}, config_revision="test-v1")
        sizes = []
        seen = []
        receipts = {}

        def check(targets, conn):
            sizes.append(len(targets))
            for item in targets:
                self.assertEqual({"id", "target_id", "account_id", "ordinal"}, set(item))
                seen.append((item["target_id"], item["account_id"], item["ordinal"]))
                receipts[item["id"]] = {"target_id": item["id"], "status": "ready"}
            return [receipts[item["id"]] for item in targets]

        frozen = bulk.freeze_selection(selected["id"], preflight=check, preflight_identity_only=True)
        self.assertEqual(5001, frozen["target_count"])
        self.assertEqual([5000, 1], sizes)
        self.assertEqual([(account_id, account_id, ordinal) for ordinal, account_id in enumerate(ids, 1)], seen)
        self.assertEqual({"ready": 5001, "waiting_account": 0, "not_executable": 0}, frozen["preflight_summary"])
        persisted = bulk_storage_scenario.identity_preflight_crosses_chunks_and_preserves_complete_evidence_database_14(selected)
        self.assertEqual(5001, len(persisted))
        for ordinal, target in enumerate(persisted, 1):
            self.assertEqual(ids[ordinal - 1], target["target_id"])
            self.assertEqual(ordinal, target["ordinal"])
            self.assertEqual({"email": emails[ids[ordinal - 1]], "created_at": "2026-10-15T10:00:00"},
                             target["display_snapshot"])
            self.assertEqual({"created_at": "2026-10-15T10:00:00", "promotion": "none", "reason_code": None,
                              "preflight": receipts[target["id"]]}, target["match_evidence"])
            self.assertEqual(frozen["selected_at"], datetime.fromisoformat(target["baseline"]["plan_check"].pop("frozen_at")))
            self.assertEqual({"plan_type": "free", "current_plan_type": "free", "promotion": "none",
                              "has_password": False, "totp_enabled": False, "has_access_token": True,
                              "codex_credential_state": None, "plan_check": {
                                  "product": "plus", "status": "success", "ok": True, "countries": None,
                                  "partial": None, "checked_at": None, "plus_offer_kind": "none", "stale": None,
                                  "country_results": None, "promotions": None}}, target["baseline"])

    def test_invalid_second_preflight_chunk_rolls_back_selection_and_callback_writes(self):
        account_id = self.accounts(1)[0]
        before = bulk_record_facts.snapshot_account( account_id)
        for identity_only in (False, True):
            with self.subTest(identity_only=identity_only):
                selected = bulk.create_selection(
                    request_key=f"invalid-preflight-{identity_only}",
                    source={"kind": "ids", "ids": [account_id, *range(10000, 15000)]},
                    operation_key="plan_check", config_revision="test-v1",
                )
                sizes = []

                def invalid_second_chunk(targets, conn):
                    sizes.append(len(targets))
                    if len(sizes) == 2:
                        return []
                    records.patch_row(records.ACCOUNTS, account_id, {"email": "rollback@example.test"}, conn=conn)
                    return [{"target_id": item["id"], "status": "ready"} for item in targets]

                with self.assertRaises(common.BulkError) as error:
                    bulk.freeze_selection(selected["id"], preflight=invalid_second_chunk,
                                          preflight_identity_only=identity_only)
                self.assertEqual("invalid_preflight_receipts", error.exception.code)
                self.assertEqual([5000, 1], sizes)
                restored = bulk.get_selection(selected["id"])
                self.assertEqual("preparing", restored["state"])
                self.assertIsNone(restored["target_count"])
                self.assertEqual([], restored["targets"])
                self.assertEqual({}, restored["preflight_summary"])
                self.assertIsNone(restored["preflight_at"])
                self.assertIsNone(restored["selected_at"])
                self.assertEqual(before, bulk_record_facts.snapshot_account( account_id))

    def test_preflight_and_same_members_new_batch(self):
        ids = self.accounts(3)
        selected = bulk.create_selection(
            request_key="preflight",
            source={"kind": "ids", "ids": ids},
            operation_key="plan_check",
            config_revision="test-v1",
        )

        snapshots = []

        def preflight(targets, conn):
            for target in targets:
                self.assertEqual({"id", "target_id", "account_id", "ordinal", "display_snapshot", "baseline", "match_evidence"},
                                 set(target))
                self.assertEqual(target["target_id"], target["account_id"])
            snapshots.extend(targets)
            return [{"target_id": item["id"], "status": "ready", "reason_code": None} for item in targets]

        frozen = bulk.freeze_selection(selected["id"], preflight=preflight)
        self.assertEqual(3, frozen["preflight_summary"]["ready"])
        for callback_target, persisted in zip(snapshots, bulk.get_selection(selected["id"])["targets"], strict=True):
            self.assertEqual(callback_target["display_snapshot"], persisted["display_snapshot"])
            self.assertEqual(callback_target["baseline"], persisted["baseline"])
            self.assertEqual(callback_target["match_evidence"],
                             {key: value for key, value in persisted["match_evidence"].items() if key != "preflight"})
        first = self.consume(frozen)
        new = bulk.create_selection(
            request_key="new-batch-from-old",
            source={"kind": "batch_targets", "batch_id": first["id"], "selection": {"kind": "all"}},
            operation_key="plan_check",
            config_revision="test-v1",
        )
        second = self.consume(bulk.freeze_selection(new["id"]))
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(3, second["target_count"])
        self.assertNotEqual(
            bulk.list_targets(first["id"])["items"][0]["id"], bulk.list_targets(second["id"])["items"][0]["id"]
        )

    def test_manual_retry_keeps_root_task_and_owns_new_run(self):
        from core.bulk_operations.adapters import submit_chunk

        batch = self.batch(1)
        bulk.process_batch(batch["id"], submit_chunk)
        old = bulk.list_targets(batch["id"])["items"][0]
        with common.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {common.table('operation_runs')} SET status='failed',error_code='test_timeout' WHERE id=%s",
                (old["run_id"],),
            )
            cur.execute(f"UPDATE {common.table('operation_tasks')} SET status='failed' WHERE id=%s", (old["task_id"],))
            records.patch_row(records.ACCOUNTS, old["account_id"], changes={"plan_check_status": "failed"}, conn=conn)
            bulk.record_managed_change(conn, old["target_round_id"])
        bulk.project_pending()
        new = bulk.create_round(
            batch["id"],
            request_key="manual-root-retry",
            source={"view": "current"},
            selection={"kind": "result_filter", "states": ["failed"]},
        )
        bulk.freeze_round(new["id"])
        bulk.process_batch(batch["id"], submit_chunk)
        current = bulk.list_targets(batch["id"])["items"][0]
        self.assertEqual(old["task_id"], current["task_id"])
        self.assertNotEqual(old["run_id"], current["run_id"])
        with facts.scope_1():
            observed_14 = facts.manual_retry_keeps_root_task_and_owns_new_run_facts_14()
            self.assertEqual(1, observed_14["total"])
            observed_15 = facts.manual_retry_keeps_root_task_and_owns_new_run_facts_15()
            self.assertEqual(2, observed_15["total"])
