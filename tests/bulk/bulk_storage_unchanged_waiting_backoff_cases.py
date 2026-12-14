"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
from unittest.mock import patch
from core.storage.operations import bulk, bulk_common as common
from tests.storage_support import bulk_storage_scenario
from tests.storage_support import bulk_storage_facts as facts


class BulkStorageTestsPart5:
    def test_unchanged_waiting_backoff_does_not_emit_projection_storm(self):
        batch = self.batch(1)

        def waiting(conn, targets, context):
            return [
                {
                    "target_round_id": item["id"],
                    "disposition": "waiting_account",
                    "reason_code": "account_busy",
                    "blocker_run_id": 1234,
                }
                for item in targets
            ]

        bulk.process_batch(batch["id"], waiting)
        bulk.project_pending()
        target = bulk.list_targets(batch["id"])["items"][0]
        with facts.scope_1():
            observed_25 = facts.unchanged_waiting_backoff_does_not_emit_projection_storm_facts_25(target)
            revision = observed_25["source_revision"]
            facts.unchanged_waiting_backoff_does_not_emit_projection_storm_facts_26(target)
        bulk.process_batch(batch["id"], waiting)
        with facts.scope_1():
            observed_28 = facts.unchanged_waiting_backoff_does_not_emit_projection_storm_facts_28(target)
            row = observed_28
            self.assertEqual(revision, row["source_revision"])
            self.assertEqual(2, row["prepare_attempts"])
            self.assertTrue(row["backed_off"])
            observed_29 = facts.unchanged_waiting_backoff_does_not_emit_projection_storm_facts_29()
            self.assertEqual(0, observed_29["total"])

    def test_projection_error_isolated_and_keeps_original_results_for_retry(self):
        first = self.batch(1)
        second = self.batch(1)
        bulk.process_batch(first["id"], self.submitter)
        bulk.process_batch(second["id"], self.submitter)
        from core.bulk_operations.results import project_many as real_project

        def projected(evidence, **kwargs):
            if any(item["batch_id"] == first["id"] for item in evidence):
                raise common.BulkError("adapter_contract_violation", "测试适配契约错误", 500)
            return real_project(evidence, **kwargs)

        with patch("core.bulk_operations.results.project_many", side_effect=projected):
            bulk.project_pending()
        self.assertEqual(1, bulk.get_batch(second["id"])["counts"]["queued"])
        broken = bulk.get_batch(first["id"])
        self.assertEqual("failed", broken["projection"]["state"])
        self.assertEqual("adapter_contract_violation", broken["projection"]["error_code"])
        self.assertEqual(1, broken["counts"]["pending_submit"])
        bulk_storage_scenario.projection_error_isolated_and_keeps_original_results_for_retry_database_13(first)
        bulk.project_pending()
        self.assertEqual(1, bulk.get_batch(first["id"])["counts"]["queued"])
        self.assertEqual("current", bulk.get_batch(first["id"])["projection"]["state"])

    def test_round_source_all_and_explicit_targets_respect_frozen_round_members(self):
        batch = self.batch(5)
        roots = bulk.list_targets(batch["id"])["items"]
        members = [item["id"] for item in roots[:2]]
        retry = bulk.create_round(
            batch["id"],
            request_key="two-source-members",
            source={"view": "current"},
            selection={"kind": "targets", "target_ids": members},
        )
        bulk.freeze_round(retry["id"])
        copied = bulk.create_selection(
            request_key="copy-two-source-round",
            source={
                "kind": "batch_targets",
                "batch_id": batch["id"],
                "view": "round",
                "round_id": retry["id"],
                "selection": {"kind": "all"},
            },
            operation_key="plan_check",
            config_revision="test-v1",
        )
        frozen = freeze_account_selection(copied["id"])
        self.assertEqual(2, frozen["target_count"])
        copied_ids = {item["target_id"] for item in bulk.get_selection(copied["id"])["items"]}
        self.assertEqual({item["account_id"] for item in roots[:2]}, copied_ids)
        invalid = bulk.create_selection(
            request_key="copy-outside-source-round",
            source={
                "kind": "batch_targets",
                "batch_id": batch["id"],
                "view": "round",
                "round_id": retry["id"],
                "selection": {"kind": "targets", "target_ids": [roots[2]["id"]]},
            },
            operation_key="plan_check",
            config_revision="test-v1",
        )
        with self.assertRaises(common.BulkError) as error:
            freeze_account_selection(invalid["id"])
        self.assertEqual("target_outside_round", error.exception.code)
        next_round = bulk.create_round(
            batch["id"],
            request_key="retry-outside-source-round",
            source={"view": "round", "round_id": retry["id"]},
            selection={"kind": "targets", "target_ids": [roots[2]["id"]]},
        )
        with self.assertRaises(common.BulkError) as error:
            bulk.freeze_round(next_round["id"])
        self.assertEqual("target_outside_round", error.exception.code)
